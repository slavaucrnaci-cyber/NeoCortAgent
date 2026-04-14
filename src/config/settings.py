import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    ENV = os.getenv("ENV", "dev")
    LOG_LEVEL = os.getenv("LOG_LEVEL", "info")
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    VALID_API_KEYS = [k.strip() for k in os.getenv("VALID_API_KEYS", "").split(",") if k.strip()]
    JWT_SECRET = os.getenv("JWT_SECRET", "dev_secret")
    NEO4J_URI = os.getenv("NEO4J_URI", "")
    NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
    NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "")
    GCS_BUCKET = os.getenv("GCS_SNAPSHOT_BUCKET", "neocortex-snapshots-dev")
    MAX_ITERATIONS = int(os.getenv("MAX_ITERATIONS", "3"))

settings = Settings()

#Назначение: Централизованная загрузка настроек из .env / переменных окружения.