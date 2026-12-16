from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_role
from app.db.session import get_db
from app.models.comment import Comment
from app.models.user import User
from app.schemas.user import UserOut

router = APIRouter(
    prefix="/admin",
    tags=["Admin"],
    dependencies=[Depends(require_role("admin"))],
)


class RoleUpdate(BaseModel):
    role: Literal["user", "organizer", "admin"]


@router.get("/users", response_model=list[UserOut], summary="List all users (admin only)")
def list_users(db: Session = Depends(get_db)):
    return db.scalars(select(User).order_by(User.id)).all()


@router.patch("/users/{user_id}/role", response_model=UserOut, summary="Change a user's role (admin only)")
def update_user_role(
    user_id: int,
    data: RoleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    if user.id == current_user.id and data.role != "admin":
        raise HTTPException(status_code=400, detail="You cannot remove your own admin role")
    user.role = data.role
    db.commit()
    db.refresh(user)
    return user


@router.delete("/comments/{comment_id}", status_code=204, summary="Delete any comment (admin only)")
def delete_comment(comment_id: int, db: Session = Depends(get_db)):
    comment = db.get(Comment, comment_id)
    if comment is None:
        raise HTTPException(status_code=404, detail="Comment not found")
    db.delete(comment)
    db.commit()