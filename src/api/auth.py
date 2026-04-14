import os
from fastapi import Security, HTTPException, status
from fastapi.security import APIKeyHeader

API_KEY_HEADER = APIKeyHeader(name="X-API-Key", auto_error=False)

async def verify_api_key(api_key: str = Security(API_KEY_HEADER)) -> str:
    valid = os.getenv("VALID_API_KEYS", "").split(",")
    if not api_key or api_key.strip() not in valid:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")
    return api_key

#Назначение: Middleware для проверки API-ключей.