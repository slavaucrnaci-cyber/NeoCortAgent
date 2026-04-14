import os, json, hashlib
from datetime import datetime
from src.core.agent_state import AgentState
from src.core.contracts import StateSnapshot
from src.config.settings import settings

async def save_snapshot(state: AgentState) -> dict:
    ts = datetime.utcnow().isoformat()
    payload = {k: v for k, v in state.items() if k not in ["input", "wuxing"]}
    h = hashlib.sha256(json.dumps(payload, default=str).encode()).hexdigest()[:8]
    ver_id = f"{ts}_{h}"
    
    snap_data = json.dumps(payload, ensure_ascii=False, indent=2)
    
    if settings.ENV == "prod":
        from google.cloud import storage
        client = storage.Client()
        bucket = client.bucket(settings.GCS_BUCKET)
        blob = bucket.blob(f"vcs/{ver_id}.json")
        blob.upload_from_string(snap_data, content_type="application/json")
    else:
        os.makedirs("snapshots", exist_ok=True)
        with open(f"snapshots/{ver_id}.json", "w", encoding="utf-8") as f:
            f.write(snap_data)
            
    return {"snapshot_id": ver_id}

#Назначение: Версионирование состояний. В продакшене сохраняет снапшоты в Google Cloud Storage.