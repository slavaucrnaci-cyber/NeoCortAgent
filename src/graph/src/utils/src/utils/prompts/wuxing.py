from langchain_core.prompts import ChatPromptTemplate

WUXING_CLASSIFIER_PROMPT = ChatPromptTemplate.from_messages([
    ("system", "Ты — аналитик У-Син. Верни ТОЛЬКО JSON: {wood, fire, earth, metal, water, dominant, deficit, reasoning}. Сумма ~1.0. Текст: {text}"),
    ("human", "{text}")
])

#Назначение: Системный промпт для классификации стихий У-Син.