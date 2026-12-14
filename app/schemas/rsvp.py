from datetime import datetime

from pydantic import BaseModel, ConfigDict


# what the frontend get back from us
class RSVPOut(BaseModel):
    # lets pydantic read straight from the database object
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    event_id: int
    status: str
    created_at: datetime