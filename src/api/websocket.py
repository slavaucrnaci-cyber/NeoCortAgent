import json, asyncio
from fastapi import WebSocket, WebSocketDisconnect
from src.graph.neocortex_graph import build_graph

manager_connections: dict[str, WebSocket] = {}
app_graph = build_graph()

async def stream_session(ws: WebSocket, session_id: str, text: str):
    manager_connections[session_id] = ws
    try:
        state = {"input": {"text": text, "session_id": session_id}, "iteration": 0, "obstacles": [], "human_review": False}
        async for event in app_graph.astream_events(state, version="v2"):
            if event["event"] == "on_chat_model_stream":
                token = event["data"]["chunk"].content
                await ws.send_text(json.dumps({"type": "chunk", "token": token}))
            elif event["event"] == "on_chain_end" and event.get("name") == "vcs_snapshot":
                await ws.send_text(json.dumps({"type": "done", "snapshot_id": event["data"]["output"].get("snapshot_id")}))
        
        # Heartbeat
        while True:
            await asyncio.sleep(30)
            if ws.client_state.name == "CONNECTED":
                await ws.send_text(json.dumps({"type": "ping"}))
    except WebSocketDisconnect:
        manager_connections.pop(session_id, None)
        
        #Назначение: WebSocket-стриминг с heartbeat для Cloud Run (1 час лимит).