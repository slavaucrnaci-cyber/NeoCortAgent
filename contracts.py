from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

class WuXingVector(BaseModel):
    wood: float = Field(0.0, ge=0.0, le=1.0)
    fire: float = Field(0.0, ge=0.0, le=1.0)
    earth: float = Field(0.0, ge=0.0, le=1.0)
    metal: float = Field(0.0, ge=0.0, le=1.0)
    water: float = Field(0.0, ge=0.0, le=1.0)

class InputPayload(BaseModel):
    text: str
    session_id: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    context: Dict[str, Any] = Field(default_factory=dict)

class ShadowReport(BaseModel):
    gap_score: float
    regression_stage: Optional[str] = None
    defenses: List[str] = []
    integration_path: str
    risk_level: str = "LOW"

class AQALMatrix(BaseModel):
    quadrants: Dict[str, str]
    line_gaps: List[str]
    systemic_impact: str

class StateSnapshot(BaseModel):
    version: str
    state_hash: str
    timestamp: datetime
    data: Dict[str, Any]
    rollback_available: bool = True
    
    #Назначение: Pydantic-схемы для строгой типизации входящих/исходящих данных агента