
from datetime import datetime, timezone

import numpy as np
from cryptography.fernet import Fernet, InvalidToken

from app.core.config import settings
from app.core.face_engine import FaceEngine
from app.database.models import FaceEncoding


class EnrollmentError(Exception):
    pass


def get_embedding_cipher():
    if not settings.face_encryption_key:
        raise EnrollmentError("FACE_ENCRYPTION_KEY is not configured")

    try:
        key = settings.face_encryption_key.encode("utf-8")
        return Fernet(key)
    except (ValueError, TypeError) as exc:
        raise EnrollmentError(
            "FACE_ENCRYPTION_KEY is invalid. A valid Fernet key is required."
        ) from exc


def encrypt_embedding(embedding: np.ndarray) -> bytes:
    cipher = get_embedding_cipher()

    embedding_bytes = embedding.astype(np.float32).tobytes()

    return cipher.encrypt(embedding_bytes)


def decrypt_embedding(encrypted_embedding: bytes) -> np.ndarray:
    cipher = get_embedding_cipher()

    try:
        embedding_bytes = cipher.decrypt(encrypted_embedding)
    except InvalidToken as exc:
        raise EnrollmentError(
            "Could not decrypt the stored face embedding."
        ) from exc

    return np.frombuffer(embedding_bytes, dtype=np.float32).copy()


def build_worker_embedding(
    frame_bytes: list[bytes],
    engine: FaceEngine,
) -> np.ndarray:

    if len(frame_bytes) != settings.expected_frames:
        raise EnrollmentError(
            f"Exactly {settings.expected_frames} frames are required; "
            f"received {len(frame_bytes)}"
        )

    embeddings = []

    for index, raw in enumerate(frame_bytes, start=1):

        if len(raw) > settings.max_image_bytes:
            raise EnrollmentError(
                f"Frame {index} exceeds the maximum allowed size"
            )

        try:
            embeddings.append(engine.extract_one(raw))
        except ValueError as exc:
            raise EnrollmentError(
                f"Frame {index}: {exc}"
            ) from exc

    matrix = np.vstack(embeddings).astype(np.float32)

    mean_embedding = matrix.mean(axis=0)
    mean_norm = float(np.linalg.norm(mean_embedding))

    if not np.isfinite(mean_embedding).all() or mean_norm == 0:
        raise EnrollmentError(
            "Could not create a stable average embedding"
        )

    final_embedding = mean_embedding / mean_norm

    similarities = matrix @ final_embedding
    min_similarity = float(np.min(similarities))

    if min_similarity < settings.min_consistency:
        raise EnrollmentError(
            f"Enrollment rejected: consistency {min_similarity:.3f} "
            f"is below {settings.min_consistency:.2f}. "
            "Please recapture the face."
        )

    return final_embedding


def save_enrollment(worker, embedding: np.ndarray, db):

    existing_encoding = (
        db.query(FaceEncoding)
        .filter(FaceEncoding.worker_id == worker.worker_id)
        .first()
    )

    if existing_encoding is not None:
        raise EnrollmentError("This worker is already enrolled")

    encrypted_embedding = encrypt_embedding(embedding)

    face_encoding = FaceEncoding(
        worker_id=worker.worker_id,
        embedding=encrypted_embedding,
        image_path=None,
        created_at=datetime.now(timezone.utc).replace(tzinfo=None),
    )

    try:
        db.add(face_encoding)
        db.commit()
        db.refresh(face_encoding)

    except Exception:
        db.rollback()
        raise
