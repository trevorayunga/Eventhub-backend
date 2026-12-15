from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.comment import Comment
from app.schemas.comment import CommentRead

router = APIRouter(prefix="/comments", tags=["Comments"])


@router.get("/", response_model=list[CommentRead], summary="List comments for an event")
def list_comments(event_id: int, db: Session = Depends(get_db)):
    query = select(Comment).where(Comment.event_id == event_id).order_by(Comment.created_at)
    return db.scalars(query).all()