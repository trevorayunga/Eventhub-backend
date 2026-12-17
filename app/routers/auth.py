from fastapi import APIRouter, Depends
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_decoded_token
from app.db.session import get_db
from app.models.user import User
from app.schemas.user import UserOut

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/sync", response_model=UserOut)
def sync_user(
    decoded: dict = Depends(get_decoded_token),
    db: Session = Depends(get_db),
):
    """Call once after every login. Creates the user row on first login."""
    uid = decoded["uid"]
    email = decoded.get("email")

    user = db.query(User).filter(User.firebase_uid == uid).first()
    if user:
        return user

    # Same email already stored under a different uid (e.g. email and Google sign-in)
    user = db.query(User).filter(User.email == email).first()
    if user:
        user.firebase_uid = uid
    else:
        user = User(
            firebase_uid=uid,
            email=email,
            name=decoded.get("name") or (email.split("@")[0] if email else None),
            role="user",
        )
        db.add(user)

    try:
        db.commit()
    except IntegrityError:
        # Another request created the same user a moment ago
        db.rollback()
        return db.query(User).filter(User.firebase_uid == uid).first()

    db.refresh(user)
    return user


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user