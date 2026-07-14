import json
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from langchain_core.messages import HumanMessage, ToolMessage
from sqlalchemy.orm import Session

from . import crud, models, schemas
from .agent.graph import get_agent_graph
from .database import Base, SessionLocal, engine, get_db
from .seed import seed_hcps


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_hcps(db)
    finally:
        db.close()
    yield


app = FastAPI(title="AI-First CRM — HCP Log Interaction API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health():
    return {"status": "ok"}


# ---------------- HCPs ----------------

@app.get("/api/hcps", response_model=list[schemas.HCPOut])
def get_hcps(search: str = "", db: Session = Depends(get_db)):
    return crud.search_hcps(db, search)


# ---------------- Interactions (structured form path) ----------------

@app.get("/api/interactions", response_model=list[schemas.InteractionOut])
def get_interactions(hcp_name: str = "", db: Session = Depends(get_db)):
    return crud.list_interactions(db, hcp_name)


@app.post("/api/interactions", response_model=schemas.InteractionOut)
def create_interaction(payload: schemas.InteractionCreate, db: Session = Depends(get_db)):
    if not payload.hcp_name.strip():
        raise HTTPException(status_code=422, detail="hcp_name is required")
    return crud.create_interaction(db, payload.model_dump())


@app.put("/api/interactions/{interaction_id}", response_model=schemas.InteractionOut)
def update_interaction(interaction_id: int, payload: schemas.InteractionUpdate,
                       db: Session = Depends(get_db)):
    updated = crud.update_interaction(
        db, interaction_id, payload.model_dump(exclude_unset=True))
    if not updated:
        raise HTTPException(status_code=404, detail="Interaction not found")
    return updated


# ---------------- Follow-ups ----------------

@app.get("/api/followups", response_model=list[schemas.FollowUpOut])
def get_follow_ups(db: Session = Depends(get_db)):
    return crud.list_follow_ups(db)


# ---------------- Conversational path (LangGraph agent) ----------------

@app.post("/api/chat", response_model=schemas.ChatResponse)
def chat(payload: schemas.ChatRequest):
    config = {"configurable": {"thread_id": payload.session_id}}
    try:
        result = get_agent_graph().invoke(
            {"messages": [HumanMessage(content=payload.message)]}, config)
    except Exception as exc:  # surface Groq/agent errors cleanly to the UI
        raise HTTPException(status_code=502, detail=f"Agent error: {exc}") from exc

    messages = result["messages"]
    reply = messages[-1].content if messages else ""

    # Walk back over this turn's tool results so the UI can auto-populate the
    # form when log_interaction / edit_interaction ran.
    form_data = None
    interaction_id = None
    for msg in reversed(messages):
        if isinstance(msg, HumanMessage):
            break
        if isinstance(msg, ToolMessage) and msg.name in ("log_interaction", "edit_interaction"):
            try:
                data = json.loads(msg.content)
            except (TypeError, json.JSONDecodeError):
                continue
            if data.get("status") == "success":
                form_data = data.get("interaction")
                interaction_id = data.get("interaction_id")
                break

    return schemas.ChatResponse(reply=reply, form_data=form_data,
                                interaction_id=interaction_id)
