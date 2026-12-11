from datetime import datetime, timezone
import numpy as np
from app.core.config import settings
from app.core.face_engine import FaceEngine

class EnrollmentError(Exception):
    pass

def build_worker_embedding(frame_bytes: list[bytes], engine: FaceEngine) -> np.ndarray:
    if len(frame_bytes) != settings.expected_frames:
        raise EnrollmentError(
            f"Exactly {settings.expected_frames} frames are required; received {len(frame_bytes)}"
        )

    embeddings = []
    for index, raw in enumerate(frame_bytes, start=1):
        if len(raw) > settings.max_image_bytes:
            raise EnrollmentError(f"Frame {index} exceeds the maximum allowed size")
        try:
            embeddings.append(engine.extract_one(raw))
        except ValueError as exc:
            raise EnrollmentError(f"Frame {index}: {exc}") from exc

    matrix = np.vstack(embeddings).astype(np.float32)
    mean_embedding = matrix.mean(axis=0)
    mean_norm = float(np.linalg.norm(mean_embedding))
    if not np.isfinite(mean_embedding).all() or mean_norm == 0:
        raise EnrollmentError("Could not create a stable average embedding")

    final_embedding = mean_embedding / mean_norm

    # Consistency is cosine similarity between each normalized sample and
    # the normalized mean embedding. Reject if the weakest sample is below 0.5.
    similarities = matrix @ final_embedding
    min_similarity = float(np.min(similarities))
    if min_similarity < settings.min_consistency:
        raise EnrollmentError(
            f"Enrollment rejected: consistency {min_similarity:.3f} is below "
            f"{settings.min_consistency:.2f}. Please recapture the face."
        )

    return final_embedding

def save_enrollment(worker, embedding: np.ndarray, db):
    if worker.face_embedding is not None:
        raise EnrollmentError("This worker is already enrolled")

    worker.face_embedding = embedding.astype(float).tolist()
    worker.face_enrolled_at = datetime.now(timezone.utc)
    db.add(worker)
    db.commit()
    db.refresh(worker)
