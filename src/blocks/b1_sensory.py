import json, os
from langchain_openai import ChatOpenAI
from src.core.contracts import WuXingVector
from src.core.agent_state import AgentState
from src.utils.prompts import WUXING_CLASSIFIER_PROMPT, EGO_STAGE_CLASSIFIER_PROMPT
from src.utils.wearables import get_wearable_client

llm = ChatOpenAI(model="gpt-4o", temperature=0.1, api_key=os.getenv("OPENAI_API_KEY"))

async def process(state: AgentState) -> dict:
    payload = state["input"]
    
    wuxing_res = await (WUXING_CLASSIFIER_PROMPT | llm).ainvoke({"text": payload.text})
    wuxing_data = json.loads(wuxing_res.content)
    wuxing = WuXingVector(**{k: v for k, v in wuxing_data.items() if k in WuXingVector.__annotations__})
    
    ego_res = await (EGO_STAGE_CLASSIFIER_PROMPT | llm).ainvoke({"text": payload.text, "historical_patterns": []})
    ego_data = json.loads(ego_res.content)
    
    bio_metrics = {}
    provider = payload.context.get("wearable_provider")
    token = payload.context.get("wearable_token")
    if provider and token:
        try:
            client = get_wearable_client(provider)
            await client.connect(token)
            bio_metrics = await client.get_daily_metrics()
            await client.close()
        except Exception as e:
            bio_metrics = {"error": str(e), "fallback": True}
            
    return {
        "wuxing": wuxing,
        "ego_stage": ego_data.get("loevinger_stage"),
        "bio_metrics": bio_metrics,
        "iteration": state.get("iteration", 0) + 1
    }
    
    #Назначение: Сенсорный вход. Парсит текст, определяет У-Син, стадии Эго, подтягивает данные wearables.
