from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.firebase import verify_token
from app.db.session import get_db
from app.models.user import User

bearer = HTTPBearer()


def get_decoded_token(
    creds: HTTPAuthorizationCredentials = Depends(bearer),
) -> dict:
    # Check the Firebase token from the Authorization header.
    try:
        return verify_token(creds.credentials)
    except Exception:  # noqa: BLE001
        # Any failure (bad signature, expired, malformed) means "not logged in"
        raise HTTPException(status_code=401, detail="Invalid or expired token")


def get_current_user(
    decoded: dict = Depends(get_decoded_token),
    db: Session = Depends(get_db),
) -> User:
    user = db.query(User).filter(User.firebase_uid == decoded["uid"]).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not synced. Call POST /auth/sync first.")
    return user


def require_role(*roles: str):
    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(status_code=403, detail="Forbidden")
        return user

    return checker