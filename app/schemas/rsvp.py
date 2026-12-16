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


# answer for the RSVP button: how many seats left and what am I
class RSVPStatusOut(BaseModel):
    seats_left: int
    my_status: str | None


# one person inside the attendee list (organizer and admin only)
class AttendeeOut(BaseModel):
    user_id: int
    name: str | None
    status: str
    created_at: datetime


class AttendeePage(BaseModel):
    items: list[AttendeeOut]
    total: int
    page: int
    limit: int


# one row of the My Events page
class MyRSVPOut(BaseModel):
    event_id: int
    event_title: str
    start_time: datetime
    status: str


class MyRSVPPage(BaseModel):
    items: list[MyRSVPOut]
    total: int
    page: int
    limit: int