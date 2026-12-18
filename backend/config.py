import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    groq_api_key: str | None = os.getenv("GROQ_API_KEY") or None
    groq_model: str = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")
    openai_api_key: str | None = os.getenv("OPENAI_API_KEY") or None
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    

    yolo_model: str = os.getenv("YOLO_MODEL", "yolov8n.pt")
    detection_confidence: float = float(os.getenv("DETECTION_CONFIDENCE", "0.25"))
    detection_image_size: int = int(os.getenv("DETECTION_IMAGE_SIZE", "320"))
    match_frames_required: int = int(os.getenv("MATCH_FRAMES_REQUIRED", "1"))
    detection_max_results: int = int(os.getenv("DETECTION_MAX_RESULTS", "5"))
    next_round_delay_ms: int = int(os.getenv("NEXT_ROUND_DELAY_MS", "1800"))
    round_seconds: int = 45
    max_rounds: int = 3


settings = Settings()