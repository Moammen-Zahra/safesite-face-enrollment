
from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    UploadFile,
    status,
)
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.face_engine import get_face_engine
from app.core.security import verify_service_key
from app.database.models import FaceEncoding, User, Worker
from app.database.session import get_db
from app.schemas.enrollment import EnrollmentResponse
from app.services.enrollment_service import (
    EnrollmentError,
    build_worker_embedding,
    save_enrollment,
)


router = APIRouter(
    prefix="/enrollment",
    tags=["Face Enrollment"],
)


@router.get(
    "/status/{worker_id}",
    dependencies=[Depends(verify_service_key)],
)
def enrollment_status(
    worker_id: int,
    db: Session = Depends(get_db),
):
    worker = (
        db.query(Worker)
        .filter(Worker.worker_id == worker_id)
        .first()
    )

    if worker is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Worker not found",
        )

    existing_encoding = (
        db.query(FaceEncoding)
        .filter(FaceEncoding.worker_id == worker_id)
        .first()
    )

    return {
        "worker_id": worker_id,
        "enrollment_required": existing_encoding is None,
    }


@router.post(
    "/face/{worker_id}",
    response_model=EnrollmentResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(verify_service_key)],
)
async def enroll_face(
    worker_id: int,
    frames: Annotated[
        list[UploadFile],
        File(
            description="Exactly 20 image frames from the website camera"
        ),
    ],
    db: Session = Depends(get_db),
):
    worker = (
        db.query(Worker)
        .filter(Worker.worker_id == worker_id)
        .first()
    )

    if worker is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Worker not found",
        )

    if worker.status != "Active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Worker account is inactive",
        )

    user = (
        db.query(User)
        .filter(User.user_id == worker.user_id)
        .first()
    )

    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive",
        )

    existing_encoding = (
        db.query(FaceEncoding)
        .filter(FaceEncoding.worker_id == worker_id)
        .first()
    )

    if existing_encoding is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This worker is already enrolled",
        )

    if len(frames) != settings.expected_frames:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"Exactly {settings.expected_frames} frames are required"
            ),
        )

    contents = []

    for index, frame in enumerate(frames, start=1):
        if (
            not frame.content_type
            or not frame.content_type.startswith("image/")
        ):
            raise HTTPException(
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail=f"Frame {index} must be an image",
            )

        raw = await frame.read(
            settings.max_image_bytes + 1
        )

        if not raw:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Frame {index} is empty",
            )

        if len(raw) > settings.max_image_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"Frame {index} is too large",
            )

        contents.append(raw)

    try:
        embedding = build_worker_embedding(
            contents,
            get_face_engine(),
        )

        save_enrollment(
            worker,
            embedding,
            db,
        )

    except EnrollmentError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    except Exception:
        db.rollback()
        raise

    return EnrollmentResponse(
        success=True,
        worker_id=worker.worker_id,
        message="Face enrollment completed successfully",
        embeddings_saved=1,
    )
