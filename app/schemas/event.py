from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class EventBase(BaseModel):
    """Fields shared by 'create' and 'read'."""
    title: str = Field(min_length=1, max_length=200)  # cannot be empty
    description: str | None = None                 # optional
    venue: str = Field(min_length=1)
    start_time: datetime                              # UTC ISO 8601 string in JSON
    end_time: datetime
    capacity: int = Field(gt=0)                       # must be greater than 0
    category_id: int | None = None


class EventCreate(EventBase):
    """What the client sends to create an event.
    The server sets status and organizer_id, so they are NOT here."""


class EventUpdate(BaseModel):
    """What the client sends to edit an event. Every field is optional,
    so the client can change only what it wants."""
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    venue: str | None = Field(default=None, min_length=1)
    start_time: datetime | None = None
    end_time: datetime | None = None
    capacity: int | None = Field(default=None, gt=0)
    category_id: int | None = None


class EventOut(EventBase):
    """What the API sends back. Adds the fields the server controls."""
    id: int
    status: str
    organizer_id: int

    # Lets Pydantic read data straight from a SQLAlchemy object
    model_config = ConfigDict(from_attributes=True)


class EventPage(BaseModel):
    """Our agreed pagination format: {items, total, page, limit}."""
    items: list[EventOut]
    total: int
    page: int
    limit: int
