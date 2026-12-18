import random
import time
import uuid
from dataclasses import dataclass, field

from backend.config import settings
from backend.object_catalog import HuntObject, get_environment_objects, labels_for_object


@dataclass
class RoundState:
    id: str
    object_id: str
    target_name: str
    riddle: str
    started_at: float
    expires_at: float
    solved: bool = False
    expired: bool = False
    best_detection: str | None = None
    best_confidence: float = 0.0
    match_streak: int = 0
    last_matched_label: str | None = None


@dataclass
class GameSession:
    id: str
    player_name: str
    environment: str
    score: int = 0
    round_number: int = 0
    used_object_ids: list[str] = field(default_factory=list)
    current_round: RoundState | None = None
    created_at: float = field(default_factory=time.time)


class GameStore:
    def __init__(self) -> None:
        self.sessions: dict[str, GameSession] = {}

    def create_session(self, player_name: str, environment: str) -> GameSession:
        session = GameSession(
            id=str(uuid.uuid4()),
            player_name=player_name.strip(),
            environment=environment.lower(),
        )
        self.sessions[session.id] = session
        return session

    def get_session(self, session_id: str) -> GameSession:
        session = self.sessions.get(session_id)
        if not session:
            raise KeyError("Game session was not found.")
        return session

    def choose_next_object(self, session: GameSession) -> HuntObject:
        objects = get_environment_objects(session.environment)
        unused = [item for item in objects if item.id not in session.used_object_ids]
        if not unused:
            session.used_object_ids.clear()
            unused = objects
        return random.choice(unused)

    def start_round(self, session: GameSession, hunt_object: HuntObject, riddle: str) -> RoundState:
        now = time.time()
        session.round_number += 1
        session.used_object_ids.append(hunt_object.id)
        round_state = RoundState(
            id=str(uuid.uuid4()),
            object_id=hunt_object.id,
            target_name=hunt_object.display_name,
            riddle=riddle,
            started_at=now,
            expires_at=now + settings.round_seconds,
        )
        session.current_round = round_state
        return round_state

    def evaluate_detection(
        self,
        session: GameSession,
        round_id: str,
        detections: list[tuple[str, float]],
    ) -> tuple[bool, str]:
        round_state = session.current_round
        if not round_state or round_state.id != round_id:
            return False, "That round is no longer active."

        if round_state.solved:
            return True, "Already solved. Start the next round."

        if time.time() > round_state.expires_at:
            round_state.expired = True
            return False, "Time is up. Start the next round."

        accepted_labels = labels_for_object(round_state.object_id)
        matched_detection: tuple[str, float] | None = None
        if detections:
            best_label, best_confidence = detections[0]
            round_state.best_detection = best_label
            round_state.best_confidence = best_confidence

        for label, confidence in detections:
            if label.lower() in accepted_labels:
                matched_detection = (label, confidence)
                break

        if matched_detection:
            label, confidence = matched_detection
            if round_state.last_matched_label == label:
                round_state.match_streak += 1
            else:
                round_state.match_streak = 1
                round_state.last_matched_label = label
            round_state.best_detection = label
            round_state.best_confidence = confidence
            if round_state.match_streak >= settings.match_frames_required:
                round_state.solved = True
                session.score += 1
                return True, "Correct! You found it."
            return False, "Good, hold it steady for confirmation."

        round_state.match_streak = 0
        round_state.last_matched_label = None

        if detections:
            label, confidence = detections[0]
            return False, f"I see {label} ({confidence:.0%}), but it is not the riddle object."

        return False, "Keep searching. The camera has not found the riddle object yet."

    def reveal_answer_after_timeout(self, session: GameSession, round_id: str) -> tuple[bool, str, str]:
        round_state = session.current_round
        if not round_state or round_state.id != round_id:
            return False, "", "That round is no longer active."
        if round_state.solved:
            return False, "", "This round was already solved."
        if time.time() < round_state.expires_at:
            return False, "", "The answer is hidden until the timer reaches zero."
        round_state.expired = True
        return True, round_state.target_name, "Time is up."


store = GameStore()
