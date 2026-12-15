from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.comment import Comment
from app.models.event import Event
from app.models.user import User
from app.schemas.comment import CommentCreate, CommentRead

router = APIRouter(prefix="/comments", tags=["Comments"])


@router.get("/", response_model=list[CommentRead], summary="List comments for an event")
def list_comments(event_id: int, db: Session = Depends(get_db)):
    query = select(Comment).where(Comment.event_id == event_id).order_by(Comment.created_at)
    return db.scalars(query).all()


@router.post("/", response_model=CommentRead, status_code=201, summary="Post a comment")
def create_comment(
    data: CommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if db.get(Event, data.event_id) is None:
        raise HTTPException(status_code=404, detail="Event not found")
    comment = Comment(user_id=current_user.id, event_id=data.event_id, body=data.body)
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment