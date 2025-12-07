import os
from datetime import timedelta


class Config:
    """Base configuration"""
    DATABASE = os.environ.get("DB_URL", "./db/database.db")

    # JWT Configuration
    JWT_SECRET_KEY = os.environ.get(
        "JWT_SECRET_KEY", "your-secret-key-change-in-production")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(
        days=int(os.environ.get("JWT_EXPIRY_DAYS", "1")))
