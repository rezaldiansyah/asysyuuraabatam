"""
Automated Database Backup Service
Supports Daily (keep 7), Weekly (keep 4), and Monthly (keep 3) retention.
Uploads compressed PostgreSQL dumps (.sql.gz) to Cloudflare R2 (Phase 1)
and is extensible for Google Drive (Phase 2).
"""
import asyncio
import gzip
import json
import logging
import os
import shutil
import subprocess
import tempfile
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import text
from sqlalchemy.orm import Session

import models
from database import DATABASE_URL, SessionLocal
from storage import delete_r2_object, get_r2_client, is_r2_configured

logger = logging.getLogger(__name__)

try:
    from zoneinfo import ZoneInfo
    WIB_TZ = ZoneInfo("Asia/Jakarta")
except Exception:
    WIB_TZ = timezone(timedelta(hours=7))

RETENTION_LIMITS: Dict[str, int] = {
    "daily": 7,
    "weekly": 4,
    "monthly": 3,
}

BACKUP_PREFIX = "backups"
STATE_SECTION_KEY = "system_backup_state"
LOGS_SECTION_KEY = "system_backup_logs"
BACKUP_ADVISORY_LOCK_ID = 789123999


def _now_wib() -> datetime:
    return datetime.now(WIB_TZ)


def _normalize_pg_url(db_url: str) -> str:
    """Convert SQLAlchemy URL scheme to standard libpq postgresql:// URI."""
    if db_url.startswith("postgresql+psycopg2://"):
        return "postgresql://" + db_url[len("postgresql+psycopg2://"):]
    if db_url.startswith("postgresql+psycopg://"):
        return "postgresql://" + db_url[len("postgresql+psycopg://"):]
    if db_url.startswith("postgres://"):
        return "postgresql://" + db_url[len("postgres://"):]
    return db_url


def _get_json_content(db: Session, section_key: str, default: Any) -> Any:
    row = db.query(models.PageContent).filter(
        models.PageContent.section_key == section_key
    ).first()
    if not row or not row.content_json:
        return default
    try:
        return json.loads(row.content_json)
    except Exception:
        return default


def _set_json_content(db: Session, section_key: str, data: Any) -> None:
    row = db.query(models.PageContent).filter(
        models.PageContent.section_key == section_key
    ).first()
    payload = json.dumps(data, ensure_ascii=False)
    if not row:
        row = models.PageContent(
            section_key=section_key,
            content_json=payload,
        )
        db.add(row)
    else:
        row.content_json = payload
    db.commit()


def _append_backup_log(db: Session, entry: Dict[str, Any]) -> None:
    logs = _get_json_content(db, LOGS_SECTION_KEY, [])
    if not isinstance(logs, list):
        logs = []
    logs.insert(0, entry)
    _set_json_content(db, LOGS_SECTION_KEY, logs[:30])


def _create_compressed_dump(output_gz_path: str) -> None:
    """Create a gzip-compressed database dump at output_gz_path."""
    db_url = os.getenv("DATABASE_URL") or DATABASE_URL
    if not db_url:
        raise RuntimeError("DATABASE_URL tidak ditemukan.")

    if db_url.startswith("sqlite"):
        db_path = db_url.replace("sqlite:///", "", 1)
        if not os.path.exists(db_path):
            raise FileNotFoundError(f"File SQLite tidak ditemukan: {db_path}")
        with open(db_path, "rb") as src, gzip.open(output_gz_path, "wb", compresslevel=6) as dst:
            shutil.copyfileobj(src, dst)
        return

    pg_url = _normalize_pg_url(db_url)
    pg_dump_bin = shutil.which("pg_dump")
    if not pg_dump_bin:
        raise RuntimeError("Binary pg_dump tidak tersedia di container.")

    cmd = [
        pg_dump_bin,
        "--no-owner",
        "--no-acl",
        "--clean",
        "--if-exists",
        pg_url,
    ]
    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        with gzip.open(output_gz_path, "wb", compresslevel=6) as gz_out:
            assert proc.stdout is not None
            while True:
                chunk = proc.stdout.read(65536)
                if not chunk:
                    break
                gz_out.write(chunk)
        _, stderr_bytes = proc.communicate(timeout=300)
        if proc.returncode != 0:
            err_msg = (stderr_bytes or b"").decode("utf-8", errors="replace").strip()
            raise RuntimeError(f"pg_dump gagal (exit {proc.returncode}): {err_msg}")
    except Exception:
        if proc.poll() is None:
            proc.kill()
        raise


def list_r2_backups(tier: Optional[str] = None) -> Dict[str, List[Dict[str, Any]]]:
    """List backup objects in Cloudflare R2 grouped by tier."""
    tiers = [tier] if tier in RETENTION_LIMITS else list(RETENTION_LIMITS.keys())
    grouped: Dict[str, List[Dict[str, Any]]] = {t: [] for t in tiers}

    if not is_r2_configured():
        return grouped

    client = get_r2_client()
    bucket = os.getenv("R2_BUCKET_NAME", "asy-syuuraa-assets")

    for t in tiers:
        prefix = f"{BACKUP_PREFIX}/{t}/"
        paginator = client.get_paginator("list_objects_v2")
        items: List[Dict[str, Any]] = []
        for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
            for obj in page.get("Contents", []):
                key = obj["Key"]
                if key.endswith("/"):
                    continue
                last_mod = obj.get("LastModified")
                last_mod_wib = (
                    last_mod.astimezone(WIB_TZ).isoformat()
                    if last_mod is not None
                    else None
                )
                items.append({
                    "key": key,
                    "filename": os.path.basename(key),
                    "tier": t,
                    "size_bytes": obj.get("Size", 0),
                    "last_modified": last_mod_wib,
                    "_sort_ts": last_mod.timestamp() if last_mod is not None else 0,
                })
        items.sort(key=lambda x: (x["_sort_ts"], x["filename"]), reverse=True)
        for item in items:
            item.pop("_sort_ts", None)
        grouped[t] = items

    return grouped


def prune_r2_backups(tier: str) -> List[str]:
    """Delete oldest R2 backups in the given tier beyond RETENTION_LIMITS[tier]."""
    limit = RETENTION_LIMITS.get(tier)
    if not limit or not is_r2_configured():
        return []

    existing = list_r2_backups(tier).get(tier, [])
    if len(existing) <= limit:
        return []

    to_delete = existing[limit:]
    deleted_keys: List[str] = []
    for item in to_delete:
        key = item["key"]
        try:
            delete_r2_object(key)
            deleted_keys.append(key)
        except Exception as e:
            logger.warning(f"[Backup Prune] Gagal menghapus {key}: {e}")
    return deleted_keys


def run_backup(db: Session, tier: str = "daily", trigger: str = "manual") -> Dict[str, Any]:
    """
    Execute a database backup for the specified tier ('daily', 'weekly', 'monthly'),
    upload to Cloudflare R2, prune old backups beyond retention, and log the result.
    """
    if tier not in RETENTION_LIMITS:
        raise ValueError(f"Tier backup tidak valid: {tier}. Gunakan daily, weekly, atau monthly.")

    if not is_r2_configured():
        raise RuntimeError("Cloudflare R2 belum dikonfigurasi pada environment server.")

    started_at = _now_wib()
    t0 = time.monotonic()
    timestamp_str = started_at.strftime("%Y-%m-%d_%H%M%S")
    filename = f"db_{tier}_{timestamp_str}.sql.gz"
    r2_key = f"{BACKUP_PREFIX}/{tier}/{filename}"

    tmp_dir = tempfile.mkdtemp(prefix="asyuraa_backup_")
    local_gz_path = os.path.join(tmp_dir, filename)

    try:
        _create_compressed_dump(local_gz_path)
        size_bytes = os.path.getsize(local_gz_path)

        client = get_r2_client()
        bucket = os.getenv("R2_BUCKET_NAME", "asy-syuuraa-assets")
        client.upload_file(
            local_gz_path,
            bucket,
            r2_key,
            ExtraArgs={"ContentType": "application/gzip"},
        )

        pruned_keys = prune_r2_backups(tier)
        duration_ms = int((time.monotonic() - t0) * 1000)

        state = _get_json_content(db, STATE_SECTION_KEY, {})
        if not isinstance(state, dict):
            state = {}
        if tier == "daily":
            state["last_daily_date"] = started_at.strftime("%Y-%m-%d")
        elif tier == "weekly":
            iso_year, iso_week, _ = started_at.isocalendar()
            state["last_weekly_week"] = f"{iso_year}-W{iso_week:02d}"
        elif tier == "monthly":
            state["last_monthly_month"] = started_at.strftime("%Y-%m")
        state["last_success_at"] = started_at.isoformat()
        state["last_success_tier"] = tier
        state["last_success_file"] = filename
        _set_json_content(db, STATE_SECTION_KEY, state)

        log_entry = {
            "timestamp": started_at.isoformat(),
            "tier": tier,
            "trigger": trigger,
            "status": "success",
            "filename": filename,
            "key": r2_key,
            "destination": "Cloudflare R2",
            "size_bytes": size_bytes,
            "duration_ms": duration_ms,
            "pruned_count": len(pruned_keys),
            "pruned_files": [os.path.basename(k) for k in pruned_keys],
            "error": None,
        }
        _append_backup_log(db, log_entry)
        logger.info(f"[Backup] {tier} ({trigger}) berhasil: {r2_key} ({size_bytes} bytes, pruned={len(pruned_keys)})")
        return log_entry

    except Exception as exc:
        duration_ms = int((time.monotonic() - t0) * 1000)
        log_entry = {
            "timestamp": started_at.isoformat(),
            "tier": tier,
            "trigger": trigger,
            "status": "failed",
            "filename": filename,
            "key": r2_key,
            "destination": "Cloudflare R2",
            "size_bytes": 0,
            "duration_ms": duration_ms,
            "pruned_count": 0,
            "pruned_files": [],
            "error": str(exc),
        }
        try:
            _append_backup_log(db, log_entry)
        except Exception:
            pass
        logger.error(f"[Backup] {tier} ({trigger}) gagal: {exc}")
        raise
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def generate_backup_download_url(key: str, expires_in: int = 300) -> str:
    """Generate a short-lived presigned URL to download a backup object from R2."""
    if not key.startswith(f"{BACKUP_PREFIX}/"):
        raise ValueError("Path backup tidak valid.")
    client = get_r2_client()
    bucket = os.getenv("R2_BUCKET_NAME", "asy-syuuraa-assets")
    filename = os.path.basename(key)
    return client.generate_presigned_url(
        "get_object",
        Params={
            "Bucket": bucket,
            "Key": key,
            "ResponseContentDisposition": f'attachment; filename="{filename}"',
        },
        ExpiresIn=expires_in,
    )


def delete_backup_object(key: str) -> None:
    """Delete a specific backup object in R2 after validating prefix."""
    if not key.startswith(f"{BACKUP_PREFIX}/"):
        raise ValueError("Path backup tidak valid.")
    delete_r2_object(key)


def get_backup_status(db: Session) -> Dict[str, Any]:
    """Return full backup configuration, current files in R2, and execution history."""
    r2_ready = is_r2_configured()
    files_by_tier = list_r2_backups() if r2_ready else {"daily": [], "weekly": [], "monthly": []}
    state = _get_json_content(db, STATE_SECTION_KEY, {})
    logs = _get_json_content(db, LOGS_SECTION_KEY, [])

    total_files = sum(len(v) for v in files_by_tier.values())
    total_size_bytes = sum(
        item.get("size_bytes", 0)
        for items in files_by_tier.values()
        for item in items
    )

    return {
        "r2_configured": r2_ready,
        "r2_bucket": os.getenv("R2_BUCKET_NAME", "asy-syuuraa-assets") if r2_ready else None,
        "gdrive_configured": False,
        "gdrive_status": "Tahap 2 (Menunggu setup OAuth2 Gmail)",
        "retention": RETENTION_LIMITS,
        "schedules": {
            "daily": "Setiap hari pukul 02:00 WIB (simpan 7 terbaru)",
            "weekly": "Setiap hari Minggu pukul 02:30 WIB (simpan 4 terbaru)",
            "monthly": "Setiap tanggal 1 pukul 03:00 WIB (simpan 3 terbaru)",
        },
        "total_files": total_files,
        "total_size_bytes": total_size_bytes,
        "state": state if isinstance(state, dict) else {},
        "files": files_by_tier,
        "logs": logs if isinstance(logs, list) else [],
    }


def _run_due_scheduled_backups() -> None:
    """Check and run due daily/weekly/monthly backups using a Postgres advisory lock."""
    if not is_r2_configured():
        return

    db = SessionLocal()
    is_postgres = "postgresql" in str(db.bind.url) if db.bind else False
    lock_acquired = False

    try:
        if is_postgres:
            res = db.execute(text(f"SELECT pg_try_advisory_lock({BACKUP_ADVISORY_LOCK_ID})")).scalar()
            lock_acquired = bool(res)
            if not lock_acquired:
                return

        now = _now_wib()
        state = _get_json_content(db, STATE_SECTION_KEY, {})
        if not isinstance(state, dict):
            state = {}

        today_str = now.strftime("%Y-%m-%d")
        iso_year, iso_week, _ = now.isocalendar()
        week_str = f"{iso_year}-W{iso_week:02d}"
        month_str = now.strftime("%Y-%m")

        # 1. Daily backup at >= 02:00 WIB
        if now.hour >= 2 and state.get("last_daily_date") != today_str:
            try:
                run_backup(db, tier="daily", trigger="scheduled")
            except Exception as e:
                logger.error(f"[Backup Scheduler] Daily backup error: {e}")

        # 2. Weekly backup on Sunday (weekday == 6) at >= 02:30 WIB
        if now.weekday() == 6 and (now.hour > 2 or (now.hour == 2 and now.minute >= 30)):
            if state.get("last_weekly_week") != week_str:
                try:
                    run_backup(db, tier="weekly", trigger="scheduled")
                except Exception as e:
                    logger.error(f"[Backup Scheduler] Weekly backup error: {e}")

        # 3. Monthly backup on 1st day of month at >= 03:00 WIB
        if now.day == 1 and now.hour >= 3:
            if state.get("last_monthly_month") != month_str:
                try:
                    run_backup(db, tier="monthly", trigger="scheduled")
                except Exception as e:
                    logger.error(f"[Backup Scheduler] Monthly backup error: {e}")

    except Exception as e:
        logger.error(f"[Backup Scheduler] Loop check error: {e}")
    finally:
        if is_postgres and lock_acquired:
            try:
                db.execute(text(f"SELECT pg_advisory_unlock({BACKUP_ADVISORY_LOCK_ID})"))
            except Exception:
                pass
        db.close()


async def backup_scheduler_loop() -> None:
    """Background asyncio loop that checks every 60s for due scheduled backups."""
    await asyncio.sleep(20)
    logger.info("[Backup Scheduler] Background scheduler aktif (WIB).")
    while True:
        try:
            await asyncio.to_thread(_run_due_scheduled_backups)
        except Exception as e:
            logger.error(f"[Backup Scheduler] Unexpected error: {e}")
        await asyncio.sleep(60)
