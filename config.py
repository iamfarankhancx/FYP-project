import os
import secrets
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    """Application configuration supporting both Supabase and Local SQLite modes."""

    BASE_DIR = BASE_DIR
    APP_NAME = "AI-Generated Image & Deepfake Detection System"
    APP_SHORT_NAME = "Deepfake & Image Detector"
    APP_SUBTITLE = "Image & Face Verification"
    VIDEO_FEATURE_LOCKED = True
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY", secrets.token_hex(32))

    # Persist secret key locally in dev so sessions survive restarts
    _secret_file = BASE_DIR / "instance" / ".secret_key"
    if not os.getenv("FLASK_SECRET_KEY"):
        _secret_file.parent.mkdir(parents=True, exist_ok=True)
        if _secret_file.exists():
            SECRET_KEY = _secret_file.read_text(encoding="utf-8").strip()
        else:
            _secret_file.write_text(SECRET_KEY, encoding="utf-8")

    # Storage & Database paths
    INSTANCE_DIR = BASE_DIR / "instance"
    SQLITE_DB_PATH = INSTANCE_DIR / "fyp_detector.db"
    STORAGE_DIR = INSTANCE_DIR / "storage"
    UPLOAD_DIR = STORAGE_DIR / "uploads"
    HEATMAP_DIR = STORAGE_DIR / "heatmaps"
    REPORT_DIR = STORAGE_DIR / "reports"
    FRAME_DIR = STORAGE_DIR / "frames"
    MODEL_WEIGHTS_DIR = BASE_DIR / "ml" / "weights"

    # Optional Supabase Configuration (activated automatically when configured)
    SUPABASE_URL = os.getenv("SUPABASE_URL", "").strip()
    SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY", "").strip()
    SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()
    SUPABASE_STORAGE_BUCKET = os.getenv("SUPABASE_STORAGE_BUCKET", "media-analyses")
    USE_SUPABASE = bool(SUPABASE_URL and (SUPABASE_SERVICE_ROLE_KEY or SUPABASE_ANON_KEY))

    # Upload & Security Constraints (Table 1.1 - Application Security)
    MAX_IMAGE_SIZE_MB = 15
    MAX_VIDEO_SIZE_MB = 60
    MAX_CONTENT_LENGTH = MAX_VIDEO_SIZE_MB * 1024 * 1024

    ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff"}
    ALLOWED_VIDEO_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv", ".webm"}
    ALLOWED_IMAGE_MIMES = {
        "image/jpeg",
        "image/png",
        "image/webp",
        "image/bmp",
        "image/tiff",
    }
    ALLOWED_VIDEO_MIMES = {
        "video/mp4",
        "video/x-msvideo",
        "video/quicktime",
        "video/x-matroska",
        "video/webm",
    }

    # Rate Limiting (Solution 4: Defensive handling of adversarial probing)
    RATE_LIMIT_LOGIN = (10, 300)        # 10 attempts per 5 minutes
    RATE_LIMIT_UPLOAD = (20, 600)       # 20 analyses per 10 minutes
    RATE_LIMIT_API = (60, 60)           # 60 requests per minute

    # Detection Thresholds & Model Registry (Solution 2: Versioned models)
    DETECTION_THRESHOLD = float(os.getenv("DETECTION_THRESHOLD", "0.55"))
    VIDEO_DEFAULT_SAMPLE_FPS = float(os.getenv("VIDEO_SAMPLE_FPS", "1.0"))
    VIDEO_MAX_SAMPLED_FRAMES = int(os.getenv("VIDEO_MAX_FRAMES", "30"))

    AI_MODEL_NAME = "EfficientNet-B0-ForensicHybrid"
    AI_MODEL_VERSION = "v1.2.0"
    DEEPFAKE_MODEL_NAME = "EfficientNet-B0-FaceTrace"
    DEEPFAKE_MODEL_VERSION = "v1.2.0"

    # Session Cookie Security
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.getenv("FLASK_ENV") == "production"

    @classmethod
    def ensure_directories(cls):
        for path in [
            cls.INSTANCE_DIR,
            cls.STORAGE_DIR,
            cls.UPLOAD_DIR,
            cls.HEATMAP_DIR,
            cls.REPORT_DIR,
            cls.FRAME_DIR,
            cls.MODEL_WEIGHTS_DIR,
        ]:
            path.mkdir(parents=True, exist_ok=True)
