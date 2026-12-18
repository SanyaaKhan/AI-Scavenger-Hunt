import asyncio
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.config import settings
from backend.cv import ObjectDetector
from backend.game import store
from backend.nlp import RiddleGenerator
from backend.object_catalog import ENVIRONMENTS, get_environment_objects
from backend.schemas import (
    DetectRequest,
    DetectionResponse,
    NextRoundRequest,
    StartGameRequest,
    TimeoutRoundRequest,
)


BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(title="AI Scavenger Hunt", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

riddle_generator = RiddleGenerator()
detector = ObjectDetector()
detector.warm_up()

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
async def health() -> dict[str, object]:
    return {
        "status": "ok",
        "round_seconds": settings.round_seconds,
        "nlp_provider": riddle_generator.provider,
        "detector": detector.status(),
        "match_frames_required": settings.match_frames_required,
        "next_round_delay_ms": settings.next_round_delay_ms,
    }


@app.get("/api/environments")
async def environments() -> dict[str, object]:
    return {
        "environments": [
            {
                "id": environment_id,
                "name": environment_id.replace("_", " ").title(),
                "objects": [item.display_name for item in get_environment_objects(environment_id)],
            }
            for environment_id in ENVIRONMENTS
        ]
    }


@app.post("/api/game/start")
async def start_game(payload: StartGameRequest) -> dict[str, object]:
    if payload.environment.lower() not in ENVIRONMENTS:
        raise HTTPException(status_code=400, detail="Unsupported environment.")
    session = store.create_session(payload.player_name, payload.environment)
    return serialize_session(session)


@app.post("/api/round/next")
async def next_round(payload: NextRoundRequest) -> dict[str, object]:
    try:
        session = store.get_session(payload.session_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    if session.round_number >= settings.max_rounds:
        return {
            "game_over": True,
            "message": f"Game complete. Final score: {session.score}/{settings.max_rounds}.",
            "session": serialize_session(session),
        }

    hunt_object = store.choose_next_object(session)
    riddle = await riddle_generator.generate(hunt_object, session.environment)
    round_state = store.start_round(session, hunt_object, riddle)
    return {
        "game_over": False,
        "round": serialize_round(round_state),
        "session": serialize_session(session),
    }


@app.post("/api/detect", response_model=DetectionResponse)
async def detect(payload: DetectRequest) -> DetectionResponse:
    try:
        session = store.get_session(payload.session_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    round_state = session.current_round
    if not round_state or round_state.id != payload.round_id:
        raise HTTPException(status_code=409, detail="No active matching round.")

    detections = await asyncio.to_thread(detector.detect_from_data_url, payload.image_data)
    detection_pairs = [(item.label, item.confidence) for item in detections]
    matched, message = store.evaluate_detection(session, payload.round_id, detection_pairs)

    if not detector.loaded:
        message = "Detector is loading. Keep the object steady."

    return DetectionResponse(
        matched=matched,
        round_complete=matched,
        score=session.score,
        detections=prioritize_detections(round_state.object_id, detections),
        message=message,
    )


@app.post("/api/round/timeout")
async def round_timeout(payload: TimeoutRoundRequest) -> dict[str, object]:
    try:
        session = store.get_session(payload.session_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    can_reveal, answer, message = store.reveal_answer_after_timeout(session, payload.round_id)
    if not can_reveal:
        raise HTTPException(status_code=409, detail=message)

    return {
        "answer": answer,
        "message": message,
        "session": serialize_session(session),
    }


@app.get("/api/session/{session_id}")
async def get_session(session_id: str) -> dict[str, object]:
    try:
        session = store.get_session(session_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return serialize_session(session)


def prioritize_detections(object_id: str, detections) -> list[dict[str, float | str]]:
    from backend.object_catalog import labels_for_object

    target_labels = labels_for_object(object_id)
    sorted_detections = sorted(
        detections,
        key=lambda item: (item.label.lower() in target_labels, item.confidence),
        reverse=True,
    )
    return [
            {"label": item.label, "confidence": round(item.confidence, 3)}
            for item in sorted_detections[: settings.detection_max_results]
    ]


def serialize_session(session) -> dict[str, object]:
    return {
        "id": session.id,
        "player_name": session.player_name,
        "environment": session.environment,
        "score": session.score,
        "round_number": session.round_number,
        "max_rounds": settings.max_rounds,
        "current_round": serialize_round(session.current_round) if session.current_round else None,
    }


def serialize_round(round_state) -> dict[str, object]:
    return {
        "id": round_state.id,
        "riddle": round_state.riddle,
        "started_at": round_state.started_at,
        "expires_at": round_state.expires_at,
        "seconds": settings.round_seconds,
        "solved": round_state.solved,
        "expired": round_state.expired,
    }
