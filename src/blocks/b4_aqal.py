from src.core.contracts import AQALMatrix
from src.core.agent_state import AgentState

async def process(state: AgentState) -> dict:
    wx = state.get("wuxing", {})
    vp_status = "Статика дефицитна" if wx.fire > 0.6 else "Баланс"
    
    return {
        "aqal_matrix": AQALMatrix(
            quadrants={
                "VL": state.get("ego_stage", "В поиске"),
                "VP": vp_status,
                "NL": "Требуется синхронизация",
                "NP": "Активная фаза"
            },
            line_gaps=["Эмоциональная регуляция", "Соматическая интеграция"],
            systemic_impact="Требуется заземление перед когнитивным спринтом"
        )
    }
    
    #Назначение: Интегральный анализ по квадрантам Уилбера.