"""API endpoints for automated & manual database backups (Cloudflare R2 / Google Drive)."""
import asyncio
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

import backup_service
import models
from database import get_db
from deps import require_permission

router = APIRouter(prefix="/system/backup", tags=["System Backup"])


class BackupRunRequest(BaseModel):
    tier: str = "daily"


@router.get("/status")
async def get_backup_status(
    current_user: models.User = Depends(require_permission("pengaturan.backup:read")),
    db: Session = Depends(get_db),
):
    """Get backup configuration, R2 files per tier, and execution logs."""
    return await asyncio.to_thread(backup_service.get_backup_status, db)


@router.post("/run")
async def run_manual_backup(
    payload: BackupRunRequest,
    current_user: models.User = Depends(require_permission("pengaturan.backup:create")),
    db: Session = Depends(get_db),
):
    """Trigger a manual database backup to Cloudflare R2 with automatic retention pruning."""
    tier = (payload.tier or "daily").strip().lower()
    if tier not in backup_service.RETENTION_LIMITS:
        raise HTTPException(
            status_code=400,
            detail="Tier tidak valid. Pilih: daily, weekly, atau monthly.",
        )
    try:
        result = await asyncio.to_thread(
            backup_service.run_backup, db, tier, "manual"
        )
        return {"message": f"Backup {tier} berhasil disimpan ke Cloudflare R2.", "result": result}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Gagal menjalankan backup: {str(exc)}")


@router.get("/download-url")
async def get_backup_download_url(
    key: str = Query(..., description="R2 object key, e.g. backups/daily/db_daily_...sql.gz"),
    current_user: models.User = Depends(require_permission("pengaturan.backup:read")),
):
    """Generate a temporary presigned URL to download a backup file."""
    try:
        url = backup_service.generate_backup_download_url(key)
        return {"url": url}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Gagal membuat tautan unduh: {str(exc)}")


@router.delete("/file")
async def delete_backup_file(
    key: str = Query(..., description="R2 object key to delete"),
    current_user: models.User = Depends(require_permission("pengaturan.backup:delete")),
):
    """Delete a specific backup file from Cloudflare R2."""
    try:
        await asyncio.to_thread(backup_service.delete_backup_object, key)
        return {"message": "File backup berhasil dihapus."}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Gagal menghapus file backup: {str(exc)}")
