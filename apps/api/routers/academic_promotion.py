"""API endpoints for classroom student mapping, enrollment history, and 1-screen bulk class promotion."""
import re
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session, joinedload

import models
from database import get_db

router = APIRouter(prefix="/academic", tags=["Academic Mapping & Promotion"])


class AssignStudentsRequest(BaseModel):
    student_ids: List[int]


class PromotionMappingItem(BaseModel):
    source_classroom_id: int
    action: str = "PROMOTE"  # PROMOTE, GRADUATE, SKIP
    target_classroom_id: Optional[int] = None
    target_classroom_name: Optional[str] = None
    target_level: Optional[int] = None
    excluded_student_ids: List[int] = []  # Students who stay back (RETAINED)


class PromotionExecuteRequest(BaseModel):
    source_year_id: int
    target_year_id: int
    mappings: List[PromotionMappingItem]
    activate_target_year: bool = False


def _upsert_enrollment(
    db: Session,
    student_id: int,
    classroom_id: Optional[int],
    academic_year_id: int,
    status: str = "ACTIVE",
    notes: Optional[str] = None,
) -> None:
    existing = db.query(models.StudentEnrollment).filter(
        models.StudentEnrollment.student_id == student_id,
        models.StudentEnrollment.academic_year_id == academic_year_id,
    ).first()
    if existing:
        existing.classroom_id = classroom_id
        existing.status = status
        if notes is not None:
            existing.notes = notes
        existing.updated_at = datetime.utcnow()
    else:
        db.add(
            models.StudentEnrollment(
                student_id=student_id,
                classroom_id=classroom_id,
                academic_year_id=academic_year_id,
                status=status,
                notes=notes,
            )
        )


def _guess_next_classroom_name(name: str, current_level: int, next_level: int) -> str:
    """Guess next grade classroom name, e.g., '3A' -> '4A', 'VII' -> 'VIII', 'IX-A' -> 'Lulus'."""
    n = (name or "").strip()
    if current_level == 7 and next_level == 8:
        return re.sub(r"\bVII\b", "VIII", n, flags=re.IGNORECASE) if "VII" in n.upper() else f"{next_level}"
    if current_level == 8 and next_level == 9:
        return re.sub(r"\bVIII\b", "IX", n, flags=re.IGNORECASE) if "VIII" in n.upper() else f"{next_level}"
    # Replace leading digit(s) matching current_level (e.g., '3A' -> '4A', '1 Abu Bakar' -> '2 Abu Bakar')
    if n.startswith(str(current_level)):
        return str(next_level) + n[len(str(current_level)):]
    return f"{next_level} ({n})"


def _is_final_level(level: int, unit_code_or_name: str) -> bool:
    u = (unit_code_or_name or "").upper()
    if "RA" in u or "PAUD" in u:
        return level >= 2
    if "SMP" in u:
        return level >= 9
    # Default SDIT
    return level >= 6


@router.post("/classrooms/{classroom_id}/students")
async def assign_students_to_classroom(
    classroom_id: int,
    payload: AssignStudentsRequest,
    db: Session = Depends(get_db),
):
    """Assign/map one or more existing students into a classroom and record enrollment history."""
    classroom = db.query(models.Classroom).filter(models.Classroom.id == classroom_id).first()
    if not classroom:
        raise HTTPException(status_code=404, detail="Rombel (Kelas) tidak ditemukan")

    if not payload.student_ids:
        raise HTTPException(status_code=400, detail="Pilih minimal 1 siswa untuk dimasukkan ke kelas.")

    students = db.query(models.Student).filter(models.Student.id.in_(payload.student_ids)).all()
    if not students:
        raise HTTPException(status_code=404, detail="Data siswa tidak ditemukan")

    updated_count = 0
    for st in students:
        st.current_classroom_id = classroom.id
        if st.unit_id != classroom.unit_id and classroom.unit_id:
            st.unit_id = classroom.unit_id
        if classroom.academic_year_id:
            _upsert_enrollment(
                db=db,
                student_id=st.id,
                classroom_id=classroom.id,
                academic_year_id=classroom.academic_year_id,
                status="ACTIVE",
            )
        updated_count += 1

    db.commit()
    return {
        "message": f"{updated_count} siswa berhasil dimasukkan ke kelas {classroom.name}.",
        "updated_count": updated_count,
        "classroom_id": classroom.id,
    }


@router.delete("/classrooms/{classroom_id}/students/{student_id}")
async def remove_student_from_classroom(
    classroom_id: int,
    student_id: int,
    db: Session = Depends(get_db),
):
    """Unassign a student from a classroom (does not delete the student record)."""
    st = db.query(models.Student).filter(
        models.Student.id == student_id,
        models.Student.current_classroom_id == classroom_id,
    ).first()
    if not st:
        raise HTTPException(status_code=404, detail="Siswa tidak ditemukan di kelas ini.")

    st.current_classroom_id = None
    db.commit()
    return {"message": f"{st.full_name} berhasil dikeluarkan dari kelas."}


@router.get("/promotion/preview")
async def preview_academic_promotion(
    source_year_id: int = Query(..., description="ID tahun ajaran asal"),
    target_year_id: int = Query(..., description="ID tahun ajaran tujuan"),
    db: Session = Depends(get_db),
):
    """Generate a 1-screen smart promotion mapping preview across all units & classrooms."""
    src_year = db.query(models.AcademicYear).filter(models.AcademicYear.id == source_year_id).first()
    tgt_year = db.query(models.AcademicYear).filter(models.AcademicYear.id == target_year_id).first()
    if not src_year or not tgt_year:
        raise HTTPException(status_code=404, detail="Tahun ajaran asal atau tujuan tidak ditemukan.")

    # Resolve all year IDs sharing the same year name (Ganjil/Genap)
    src_year_ids = [
        y.id for y in db.query(models.AcademicYear).filter(models.AcademicYear.name == src_year.name).all()
    ]
    tgt_year_ids = [
        y.id for y in db.query(models.AcademicYear).filter(models.AcademicYear.name == tgt_year.name).all()
    ]

    src_classrooms = (
        db.query(models.Classroom)
        .options(
            joinedload(models.Classroom.unit),
            joinedload(models.Classroom.students),
        )
        .filter(models.Classroom.academic_year_id.in_(src_year_ids))
        .order_by(models.Classroom.unit_id.asc(), models.Classroom.level.asc(), models.Classroom.name.asc())
        .all()
    )

    tgt_classrooms = (
        db.query(models.Classroom)
        .filter(models.Classroom.academic_year_id.in_(tgt_year_ids))
        .all()
    )

    items = []
    for src in src_classrooms:
        active_students = [
            {
                "id": s.id,
                "nis": s.nis,
                "full_name": s.full_name,
                "gender": s.gender,
            }
            for s in (src.students or [])
            if s.status == "ACTIVE"
        ]
        unit_label = src.unit.code if src.unit and src.unit.code else (src.unit.name if src.unit else "")
        is_final = _is_final_level(src.level or 0, unit_label)

        if is_final:
            action = "GRADUATE"
            target_level = src.level
            guessed_name = None
            matched_target = None
        else:
            action = "PROMOTE"
            target_level = (src.level or 0) + 1
            guessed_name = _guess_next_classroom_name(src.name, src.level or 0, target_level)
            matched_target = next(
                (
                    tc
                    for tc in tgt_classrooms
                    if tc.unit_id == src.unit_id
                    and (tc.name.strip().lower() == guessed_name.strip().lower() or tc.level == target_level)
                ),
                None,
            )

        items.append(
            {
                "source_classroom_id": src.id,
                "source_classroom_name": src.name,
                "source_level": src.level,
                "unit_id": src.unit_id,
                "unit_name": src.unit.name if src.unit else "-",
                "unit_code": unit_label,
                "active_student_count": len(active_students),
                "students": active_students,
                "action": action,
                "target_level": target_level,
                "target_classroom_id": matched_target.id if matched_target else None,
                "target_classroom_name": matched_target.name if matched_target else guessed_name,
            }
        )

    target_options = [
        {
            "id": tc.id,
            "name": tc.name,
            "level": tc.level,
            "unit_id": tc.unit_id,
        }
        for tc in tgt_classrooms
    ]

    return {
        "source_year": {"id": src_year.id, "name": src_year.name, "semester": src_year.semester},
        "target_year": {"id": tgt_year.id, "name": tgt_year.name, "semester": tgt_year.semester},
        "items": items,
        "existing_target_classrooms": target_options,
    }


@router.post("/promotion/execute")
async def execute_academic_promotion(
    payload: PromotionExecuteRequest,
    db: Session = Depends(get_db),
):
    """Execute bulk class promotion/graduation across selected classrooms and record enrollment history."""
    src_year = db.query(models.AcademicYear).filter(models.AcademicYear.id == payload.source_year_id).first()
    tgt_year = db.query(models.AcademicYear).filter(models.AcademicYear.id == payload.target_year_id).first()
    if not src_year or not tgt_year:
        raise HTTPException(status_code=404, detail="Tahun ajaran asal atau tujuan tidak ditemukan.")

    if src_year.name == tgt_year.name:
        raise HTTPException(
            status_code=400,
            detail="Tahun ajaran tujuan harus berbeda dari tahun ajaran asal (untuk Ganjil ke Genap tidak perlu naik kelas).",
        )

    promoted_count = 0
    graduated_count = 0
    retained_count = 0
    created_classrooms = 0

    for mapping in payload.mappings:
        if mapping.action == "SKIP":
            continue

        src_cr = (
            db.query(models.Classroom)
            .options(joinedload(models.Classroom.students))
            .filter(models.Classroom.id == mapping.source_classroom_id)
            .first()
        )
        if not src_cr:
            continue

        active_students = [s for s in (src_cr.students or []) if s.status == "ACTIVE"]
        excluded_ids = set(mapping.excluded_student_ids or [])

        if mapping.action == "GRADUATE":
            for st in active_students:
                if st.id in excluded_ids:
                    _upsert_enrollment(db, st.id, src_cr.id, src_year.id, status="RETAINED")
                    retained_count += 1
                    continue
                _upsert_enrollment(db, st.id, src_cr.id, src_year.id, status="GRADUATED")
                st.status = "GRADUATED"
                st.current_classroom_id = None
                graduated_count += 1
            continue

        if mapping.action == "PROMOTE":
            target_cr = None
            if mapping.target_classroom_id:
                target_cr = db.query(models.Classroom).filter(
                    models.Classroom.id == mapping.target_classroom_id
                ).first()

            if not target_cr:
                tgt_name = (mapping.target_classroom_name or "").strip()
                tgt_level = mapping.target_level if mapping.target_level is not None else (src_cr.level or 0) + 1
                if not tgt_name:
                    tgt_name = _guess_next_classroom_name(src_cr.name, src_cr.level or 0, tgt_level)

                # Check if already created in this loop or DB
                tgt_year_ids = [
                    y.id for y in db.query(models.AcademicYear).filter(models.AcademicYear.name == tgt_year.name).all()
                ]
                target_cr = db.query(models.Classroom).filter(
                    models.Classroom.unit_id == src_cr.unit_id,
                    models.Classroom.academic_year_id.in_(tgt_year_ids),
                    models.Classroom.name == tgt_name,
                ).first()

                if not target_cr:
                    target_cr = models.Classroom(
                        name=tgt_name,
                        level=tgt_level,
                        unit_id=src_cr.unit_id,
                        academic_year_id=tgt_year.id,
                        homeroom_teacher_id=None,
                    )
                    db.add(target_cr)
                    db.flush()
                    created_classrooms += 1

            for st in active_students:
                if st.id in excluded_ids:
                    _upsert_enrollment(db, st.id, src_cr.id, src_year.id, status="RETAINED")
                    retained_count += 1
                    continue

                _upsert_enrollment(db, st.id, src_cr.id, src_year.id, status="PROMOTED")
                st.current_classroom_id = target_cr.id
                _upsert_enrollment(db, st.id, target_cr.id, tgt_year.id, status="ACTIVE")
                promoted_count += 1

    if payload.activate_target_year:
        for y in db.query(models.AcademicYear).all():
            y.is_active = y.id == tgt_year.id

    db.commit()
    return {
        "message": (
            f"Proses kenaikan kelas selesai: {promoted_count} siswa naik kelas, "
            f"{graduated_count} siswa lulus, {retained_count} tinggal kelas."
        ),
        "promoted_count": promoted_count,
        "graduated_count": graduated_count,
        "retained_count": retained_count,
        "created_classrooms": created_classrooms,
    }
