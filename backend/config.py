import os

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY") or "e4b2f3d4a9c6e8f123b5d6a7c9e1f0b2d3c4e5f6a7b8c9d0e1f2a3b4c5d6e7f8"
    SQLALCHEMY_DATABASE_URI = "sqlite:///smart_utility_manager.db"
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # JWT Settings
    JWT_SECRET_KEY = SECRET_KEY  # production-grade secret
    JWT_TOKEN_LOCATION = ["headers"]  # JWT will be read from Authorization headers
    JWT_ACCESS_TOKEN_EXPIRES = 3600  # 1 hour (adjust as needed)
