import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from src.api.schemas import SessionRequest, SessionResponse, HealthResponse
from src.api.auth import verify_api_key
from src.graph.neocortex_graph import build_graph
from src.api.websocket import stream_session, manager_connections

@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.graph = build_graph()
    yield

app = FastAPI(title="Neocortex Agent", version="12.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"])

@app.get("/health", response_model=HealthResponse)
async def health():
    from datetime import datetime
    return HealthResponse(status="ok", version="12.0.0", timestamp=datetime.utcnow())

@app.post("/session", response_model=SessionResponse)
async def create_session(req: SessionRequest, api_key: str = Depends(verify_api_key)):
    graph = app.state.graph
    initial = {"input": req.model_dump(), "iteration": 0, "obstacles": [], "human_review": False}
    res = await graph.ainvoke(initial)
    return SessionResponse(
        session_id=req.session_id,
        response_text=res["response"]["text"],
        diagnostics={"wuxing": res["wuxing"].model_dump(), "shadow_risk": res["shadow_report"].risk_level},
        somatic_recipe=res["response"]["somatic_recipe"],
        action_plan=res["response"]["action_plan"],
        snapshot_id=res["snapshot_id"],
        confidence=res["response"]["confidence"]
    )

@app.websocket("/ws/{session_id}")
async def ws_endpoint(ws: WebSocket, session_id: str):
    await ws.accept()
    while True:
        data = await ws.receive_text()
        payload = __import__("json").loads(data)
        await stream_session(ws, session_id, payload.get("text", ""))
        
        #Назначение: Точка входа FastAPI. HTTP + WebSocket маршруты.