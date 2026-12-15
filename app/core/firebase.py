import os

import firebase_admin
from firebase_admin import auth as fb_auth
from firebase_admin import credentials


def init_firebase():
    if not firebase_admin._apps:
        path = os.getenv("FIREBASE_CREDENTIALS_PATH", "firebase-key.json")
        firebase_admin.initialize_app(credentials.Certificate(path))


def verify_token(token: str) -> dict:
    return fb_auth.verify_id_token(token)