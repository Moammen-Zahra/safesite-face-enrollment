
from functools import lru_cache

import cv2
import numpy as np
from insightface.app import FaceAnalysis

from app.core.config import settings


class FaceEngine:
    def __init__(self):
        self.app = FaceAnalysis(
            name=settings.insightface_model_name,
            root=settings.insightface_root,
            allowed_modules=["detection", "recognition"],
        )

        # ctx_id=-1 forces CPU; ctx_id=0 uses the first supported GPU.
        self.app.prepare(
            ctx_id=settings.insightface_ctx_id,
            det_size=(
                settings.detection_width,
                settings.detection_height,
            ),
        )

    @staticmethod
    def decode_image(raw: bytes):
        arr = np.frombuffer(raw, dtype=np.uint8)
        image = cv2.imdecode(arr, cv2.IMREAD_COLOR)

        if image is None:
            raise ValueError(
                "One of the submitted frames is not a valid image"
            )

        return image

    def extract_one(self, raw: bytes) -> np.ndarray:
        image = self.decode_image(raw)
        faces = self.app.get(image)

        if len(faces) != 1:
            raise ValueError(
                f"Each frame must contain exactly one face; "
                f"detected {len(faces)}"
            )

        face = faces[0]
        score = float(face.det_score)

        if score < settings.min_detection_score:
            raise ValueError(
                f"Face detection score {score:.3f} is below "
                f"{settings.min_detection_score:.2f}"
            )

        embedding = np.asarray(
            face.normed_embedding,
            dtype=np.float32,
        )

        if embedding.shape != (512,):
            raise ValueError(
                f"Expected a 512-dimensional embedding, "
                f"got {embedding.shape}"
            )

        norm = float(np.linalg.norm(embedding))

        if not np.isfinite(embedding).all() or norm == 0:
            raise ValueError("Invalid face embedding")

        return embedding / norm


@lru_cache(maxsize=1)
def get_face_engine() -> FaceEngine:
    return FaceEngine()
