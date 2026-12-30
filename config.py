import os
from datetime import timedelta

from dotenv import load_dotenv


load_dotenv()


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "change-this-development-secret")
    MONGODB_URI = os.environ.get("MONGODB_URI", "")
    MONGODB_DATABASE = os.environ.get("MONGODB_DATABASE", "ai_fake_news_detector")
    MODEL_PATH = os.environ.get("MODEL_PATH", "models/fake_news_model.joblib")
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "0") == "1"
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    MAX_CONTENT_LENGTH = 1 * 1024 * 1024
    UNCERTAIN_THRESHOLD = float(os.environ.get("UNCERTAIN_THRESHOLD", "0.65"))

