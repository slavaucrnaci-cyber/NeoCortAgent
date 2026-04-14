from abc import ABC, abstractmethod
from typing import Optional, Dict, Any
from datetime import datetime

class WearableClient(ABC):
    @abstractmethod
    async def connect(self, token: str) -> bool: pass
    @abstractmethod
    async def get_daily_metrics(self, date: Optional[datetime] = None) -> Dict[str, Any]: pass
    @abstractmethod
    async def close(self): pass
    
    #Назначение: Абстрактный интерфейс для клиентов носимых устройств.