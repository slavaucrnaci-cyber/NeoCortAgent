from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

class SessionRequest(BaseModel):
    text: str
    session_id: str
    context: Dict[str, Any] = Field(default_factory=dict)

class SessionResponse(BaseModel):
    session_id: str
    response_text: str
    diagnostics: Dict[str, Any]
    somatic_recipe: Optional[str]
    action_plan: List[str]
    snapshot_id: str
    confidence: float

class HealthResponse(BaseModel):
    status: str
    version: str
    timestamp: datetime
    
    #Назначение: Pydantic-модели для FastAPI-эндпоинтов.