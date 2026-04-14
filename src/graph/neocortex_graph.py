from langgraph.graph import StateGraph, END
from src.core.agent_state import AgentState
from src.blocks import b1_sensory, b3_shadow, b4_aqal, b5_synthesis, b7_vcs

def build_graph() -> object:
    workflow = StateGraph(AgentState)

    workflow.add_node("sensory_input", b1_sensory.process)
    workflow.add_node("shadow_detector", b3_shadow.process)
    workflow.add_node("aqal_analysis", b4_aqal.process)
    workflow.add_node("state_synthesis", b5_synthesis.process)
    workflow.add_node("vcs_snapshot", b7_vcs.save_snapshot)
    workflow.add_node("human_review", lambda s: {**s, "human_review": True})

    workflow.set_entry_point("sensory_input")
    workflow.add_edge("sensory_input", "shadow_detector")
    workflow.add_edge("shadow_detector", "aqal_analysis")
    workflow.add_edge("aqal_analysis", "state_synthesis")

    workflow.add_conditional_edges(
        "state_synthesis",
        b5_synthesis.check_obstacles,
        {"continue": "vcs_snapshot", "obstacle_detected": "human_review", "retry": "shadow_detector"}
    )
    workflow.add_edge("human_review", "vcs_snapshot")
    workflow.add_edge("vcs_snapshot", END)

    return workflow.compile()

#Назначение: Сборка LangGraph-конвейера и маршрутизация цикла.