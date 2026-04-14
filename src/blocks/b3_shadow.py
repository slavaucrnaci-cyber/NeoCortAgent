import json, os
from langchain_openai import ChatOpenAI
from src.core.contracts import ShadowReport
from src.core.agent_state import AgentState
from src.utils.prompts import SHADOW_DETECTOR_PROMPT

llm = ChatOpenAI(model="gpt-4o", temperature=0.05, api_key=os.getenv("OPENAI_API_KEY"))

async def process(state: AgentState) -> dict:
    shadow_res = await (SHADOW_DETECTOR_PROMPT | llm).ainvoke({
        "declared": state.get("ego_stage", "Не определено"),
        "reactive_text": state["input"].text,
        "context": str(state.get("wuxing"))
    })
    shadow_data = json.loads(shadow_res.content)
    
    return {
        "shadow_report": ShadowReport(**{k: v for k, v in shadow_data.items() if k in ShadowReport.__annotations__})
    }
    
    #Назначение: Генератор Тени. Выявляет разрыв между декларацией и реакцией.