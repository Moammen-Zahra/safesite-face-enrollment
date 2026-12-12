
import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass
class Settings:
    # SQL Server Database
    database_url: str = os.getenv("DATABASE_URL", "")

    # Internal API security
    service_api_key: str = os.getenv("SERVICE_API_KEY", "")

    # Face Embedding Encryption
    face_encryption_key: str = os.getenv("FACE_ENCRYPTION_KEY", "")

    # InsightFace
    insightface_model_name: str = os.getenv(
        "INSIGHTFACE_MODEL_NAME", "hybrid"
    )
    insightface_root: str = os.getenv("INSIGHTFACE_ROOT", ".")
    insightface_ctx_id: int = int(
        os.getenv("INSIGHTFACE_CTX_ID", "-1")
    )

    # Face Detection
    detection_width: int = int(os.getenv("DETECTION_WIDTH", "640"))
    detection_height: int = int(os.getenv("DETECTION_HEIGHT", "640"))
    min_detection_score: float = float(
        os.getenv("MIN_DETECTION_SCORE", "0.7")
    )

    # Face Enrollment
    min_consistency: float = float(
        os.getenv("MIN_CONSISTENCY", "0.5")
    )
    expected_frames: int = int(os.getenv("EXPECTED_FRAMES", "20"))
    max_image_bytes: int = int(
        os.getenv("MAX_IMAGE_BYTES", str(8 * 1024 * 1024))
    )

    # Face Recognition
    face_match_threshold: float = float(
        os.getenv("FACE_MATCH_THRESHOLD", "0.38")
    )


settings = Settings()
