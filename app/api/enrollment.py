from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.face_engine import get_face_engine
from app.core.security import get_current_worker
from app.database.models import Worker
from app.database.session import get_db
from app.schemas.enrollment import EnrollmentResponse
from app.services.enrollment_service import (
    EnrollmentError,
    build_worker_embedding,
    save_enrollment,
)
from typing import Annotated

router = APIRouter(prefix="/enrollment", tags=["Face Enrollment"])

@router.get("/status")
def enrollment_status(worker: Worker = Depends(get_current_worker)):
    return {
        "worker_id": worker.worker_id,
        "enrollment_required": worker.face_embedding is None,
    }

@router.post("/face", response_model=EnrollmentResponse, status_code=status.HTTP_201_CREATED)
async def enroll_face(
    frames: Annotated[
    list[UploadFile],
    File(description="Exactly 20 image frames from the mobile live camera")
],
    worker: Worker = Depends(get_current_worker),
    db: Session = Depends(get_db),
):
    if worker.face_embedding is not None:
        raise HTTPException(status_code=409, detail="This worker is already enrolled")

    if len(frames) != settings.expected_frames:
        raise HTTPException(
            status_code=422,
            detail=f"Exactly {settings.expected_frames} frames are required",
        )

    contents = []
    for index, frame in enumerate(frames, start=1):
        if not frame.content_type or not frame.content_type.startswith("image/"):
            raise HTTPException(status_code=415, detail=f"Frame {index} must be an image")
        raw = await frame.read()
        if not raw:
            raise HTTPException(status_code=422, detail=f"Frame {index} is empty")
        if len(raw) > settings.max_image_bytes:
            raise HTTPException(status_code=413, detail=f"Frame {index} is too large")
        contents.append(raw)

    try:
        embedding = build_worker_embedding(contents, get_face_engine())
        save_enrollment(worker, embedding, db)
    except EnrollmentError as exc:
        db.rollback()
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception:
        db.rollback()
        raise

    return EnrollmentResponse(
        success=True,
        worker_id=worker.worker_id,
        message="Face enrollment completed successfully",
        embeddings_saved=1,
    )
