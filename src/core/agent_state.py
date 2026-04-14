from typing import TypedDict, Optional, List, Dict, Any
from src.core.contracts import InputPayload, ShadowReport, AQALMatrix, WuXingVector

class AgentState(TypedDict):
    input: InputPayload
    wuxing: Optional[WuXingVector]
    ego_stage: Optional[str]
    bio_metrics: Optional[Dict[str, Any]]
    shadow_report: Optional[ShadowReport]
    aqal_matrix: Optional[AQALMatrix]
    response: Optional[Dict[str, Any]]
    iteration: int
    obstacles: List[str]
    human_review: bool
    snapshot_id: Optional[str]
    
    #Назначение: TypedDict-состояние для LangGraph-конвейера.