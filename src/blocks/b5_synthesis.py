from typing import Literal
from src.config.settings import settings
from src.core.agent_state import AgentState

async def process(state: AgentState) -> dict:
    wx = state.get("wuxing", {})
    tone = "Земля/Металл" if wx.fire > 0.5 else "Вода/Дерево"
    
    return {
        "response": {
            "text": "Интегратор, твой Огонь перегрет. Код подождёт. Верни сознание в стопы.",
            "tone": tone,
            "somatic_recipe": "3× приседания с весом (60-70%), дыхание 4-7-8, изометрия планка 90с",
            "action_plan": ["Соматический контур 15 мин", "Возврат к задаче с таймером 45/15"],
            "confidence": 0.82
        }
    }

def check_obstacles(state: AgentState) -> Literal["continue", "obstacle_detected", "retry"]:
    if state.get("iteration", 0) >= settings.MAX_ITERATIONS:
        return "obstacle_detected"
    if state.get("aqal_matrix") and "Дефицит" in str(state["aqal_matrix"].line_gaps):
        return "continue"
    return "retry"

#Назначение: Синтез ответа + Anti-Paralysis роутер.