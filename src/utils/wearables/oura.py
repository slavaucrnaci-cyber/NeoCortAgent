import aiohttp
from datetime import datetime
from typing import Optional, Dict, Any
from .base import WearableClient

class OuraClient(WearableClient):
    BASE_URL = "https://api.ouraring.com/v2"
    def __init__(self): self.session: Optional[aiohttp.ClientSession] = None
    async def connect(self, token: str) -> bool:
        self.session = aiohttp.ClientSession(headers={"Authorization": f"Bearer {token}"})
        return True
    async def get_daily_metrics(self, date: Optional[datetime] = None) -> Dict[str, Any]:
        # Упрощённый маппинг для демо. В проде: парсинг /usercollection/daily_sleep & readiness
        return {"hrv": 45.0, "resting_hr": 58, "sleep_score": 85, "stress_level": "low", "source": "oura"}
    async def close(self): 
        if self.session: await self.session.close()
        
        #Назначение: Клиент для Oura Cloud API v2.