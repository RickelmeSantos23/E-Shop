
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY")

    SQLALCHEMY_DATABASE_URI = (
        f"sqlite:///{BASE_DIR / 'instance' / 'ecommerce.db'}"
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    MAX_CONTENT_LENGTH = 5 * 1024 * 1024

    UPLOAD_FOLDER = str(
        BASE_DIR / "app" / "static" / "uploads"
    )

    MERCADOPAGO_ACCESS_TOKEN = os.getenv(
        "MERCADOPAGO_ACCESS_TOKEN"
    )

    MERCADOPAGO_PUBLIC_KEY = os.getenv(
        "MERCADOPAGO_PUBLIC_KEY"
    )
