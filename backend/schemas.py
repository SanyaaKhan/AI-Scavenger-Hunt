from pydantic import BaseModel, Field


class StartGameRequest(BaseModel):
    player_name: str = Field(min_length=1, max_length=40)
    environment: str = Field(default="home", min_length=1, max_length=40)


class NextRoundRequest(BaseModel):
    session_id: str


class TimeoutRoundRequest(BaseModel):
    session_id: str
    round_id: str


class DetectRequest(BaseModel):
    session_id: str
    round_id: str
    image_data: str


class DetectionResponse(BaseModel):
    matched: bool
    round_complete: bool
    score: int
    detections: list[dict[str, float | str]]
    message: str
