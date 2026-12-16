from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict


# what the frontend get back from us after join or cancel
class RSVPOut(BaseModel):
    # lets pydantic read straight from the database object
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    event_id: int
    status: str
    created_at: datetime


# used by the button, to know the label it must show
class RSVPStatusOut(BaseModel):
    seats_left: int
    # going, waitlist or None when user have not joined
    my_status: Optional[str] = None


class AttendeeOut(BaseModel):
    user_id: int
    # name can be empty for some users
    name: Optional[str] = None
    status: str
    created_at: datetime


class AttendeePage(BaseModel):
    items: List[AttendeeOut]
    total: int
    page: int
    limit: int


class MyRSVPOut(BaseModel):
    event_id: int
    event_title: str
    start_time: datetime
    status: str


class MyRSVPPage(BaseModel):
    items: List[MyRSVPOut]
    total: int
    page: int
    limit: int