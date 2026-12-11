import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()

@dataclass
class Settings:
    database_url: str = os.getenv(
        "DATABASE_URL",
        "sqlite:///./safesite.db"
    )
    jwt_secret: str = os.getenv("JWT_SECRET", "CHANGE_THIS_DEVELOPMENT_SECRET")
    jwt_algorithm: str = os.getenv("JWT_ALGORITHM", "HS256")
    insightface_model_name: str = os.getenv("INSIGHTFACE_MODEL_NAME", "hybrid")
    insightface_root: str = os.getenv("INSIGHTFACE_ROOT", ".")
    detection_width: int = int(os.getenv("DETECTION_WIDTH", "640"))
    detection_height: int = int(os.getenv("DETECTION_HEIGHT", "640"))
    min_detection_score: float = float(os.getenv("MIN_DETECTION_SCORE", "0.7"))
    min_consistency: float = float(os.getenv("MIN_CONSISTENCY", "0.5"))
    expected_frames: int = int(os.getenv("EXPECTED_FRAMES", "20"))
    max_image_bytes: int = int(os.getenv("MAX_IMAGE_BYTES", str(8 * 1024 * 1024)))

settings = Settings()
