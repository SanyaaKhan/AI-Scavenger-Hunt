import base64
import re
import threading
from dataclasses import dataclass
from io import BytesIO

import numpy as np
from PIL import Image

from backend.config import settings
from backend.object_catalog import all_yolo_labels


DATA_URL_PATTERN = re.compile(r"^data:image/[a-zA-Z0-9.+-]+;base64,")
IGNORED_LABELS = {"person"}
ALLOWED_LABELS = all_yolo_labels()


@dataclass
class Detection:
    label: str
    confidence: float


class ObjectDetector:
    def __init__(self) -> None:
        self.model = None
        self.error: str | None = None
        self.loaded = False
        self._load_lock = threading.Lock()

    def _load_model(self) -> None:
        if self.model:
            return
        with self._load_lock:
            if self.model:
                return
            try:
                from ultralytics import YOLO

                self.model = YOLO(settings.yolo_model)
                self.loaded = True
                self.error = None
            except Exception as exc:
                self.error = str(exc)
                self.loaded = False

    def warm_up(self) -> None:
        threading.Thread(target=self._load_model, daemon=True).start()

    def status(self) -> dict[str, object]:
        return {
            "loaded": self.loaded,
            "model": settings.yolo_model,
            "confidence_threshold": settings.detection_confidence,
            "image_size": settings.detection_image_size,
            "max_results": settings.detection_max_results,
            "error": self.error,
        }

    def detect_from_data_url(self, image_data: str) -> list[Detection]:
        if not self.model:
            self._load_model()
        if not self.model:
            return []

        image = decode_image_data(image_data)
        results = self.model.predict(
            source=image,
            conf=settings.detection_confidence,
            imgsz=settings.detection_image_size,
            verbose=False,
        )

        detections: list[Detection] = []
        for result in results:
            names = result.names
            for box in result.boxes:
                class_id = int(box.cls[0])
                label = str(names[class_id]).lower()
                if label in IGNORED_LABELS or label not in ALLOWED_LABELS:
                    continue
                confidence = float(box.conf[0])
                detections.append(Detection(label=label, confidence=confidence))

        detections.sort(key=lambda item: item.confidence, reverse=True)
        return detections[: settings.detection_max_results]


def decode_image_data(image_data: str) -> np.ndarray:
    encoded = DATA_URL_PATTERN.sub("", image_data)
    image_bytes = base64.b64decode(encoded)
    image = Image.open(BytesIO(image_bytes)).convert("RGB")
    return np.array(image)
