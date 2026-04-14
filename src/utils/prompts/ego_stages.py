from langchain_core.prompts import ChatPromptTemplate

EGO_STAGE_CLASSIFIER_PROMPT = ChatPromptTemplate.from_messages([
    ("system", "Ты — эксперт по вертикальному развитию. Верни JSON: {loevinger_stage, kegan_order, confidence, markers, regression_risk}. Текст: {text}"),
    ("human", "{text}")
])

#Назначение: Системный промпт для диагностики стадий Эго (Лоэвинджер/Кеган).