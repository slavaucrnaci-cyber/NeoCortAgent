from langchain_core.prompts import ChatPromptTemplate

SHADOW_DETECTOR_PROMPT = ChatPromptTemplate.from_messages([
    ("system", "Ты — теневой аналитик. Верни JSON: {gap_score, declared_values, reactive_patterns, defenses_detected, regression_stage, shadow_resource, risk_level, honest_mirror}. Декларация: {declared}, Текст: {reactive_text}"),
    ("human", "Анализируй разрыв")
])

#Назначение: Системный промпт для детекции Тени и защитных механизмов.