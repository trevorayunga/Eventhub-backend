from datetime import datetime

from pydantic import BaseModel, ConfigDict


class CommentCreate(BaseModel):
    event_id: int
    body: str


class CommentRead(BaseModel):
    id: int
    user_id: int
    event_id: int
    body: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)