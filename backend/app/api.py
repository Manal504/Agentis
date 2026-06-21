from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
from langgraph.types import Command
import uuid

load_dotenv()

from langgraph.checkpoint.memory import MemorySaver
from app.graph import build_graph

agentis_graph = build_graph(checkpointer=MemorySaver())
from app.tools.patient_tools import DIAGNOSTIC_QUESTIONS

app = FastAPI(
    title="Agentis API",
    description="Système multi-agents d'orientation clinique médicale",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class StartRequest(BaseModel):
    patient_case: str

class AnswerRequest(BaseModel):
    thread_id: str
    answer: str

class ResumeRequest(BaseModel):
    thread_id: str
    physician_treatment: str


sessions = {}


def _get_pending_interrupt(config):
    """Retourne (valeur_interrupt, state_values) si le graphe est en pause, sinon (None, state_values)."""
    state = agentis_graph.get_state(config)
    state_values = state.values if state else {}
    if state and state.tasks:
        for task in state.tasks:
            if task.interrupts:
                return task.interrupts[0].value, state_values
    return None, state_values


@app.get("/health")
def health():
    return {"status": "ok", "service": "Agentis API"}


@app.post("/consultation/start")
def start_consultation(req: StartRequest):
    """Démarre une consultation : initialise le graphe et retourne la première question patient."""
    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}

    sessions[thread_id] = {
        "thread_id": thread_id,
        "patient_case": req.patient_case,
        "status": "questioning",
    }

    initial_state = {
        "patient_case": req.patient_case,
        "patient_answers": [],
        "question_count": 0,
        "messages": [],
    }

    agentis_graph.invoke(initial_state, config=config)

    interrupt_value, _ = _get_pending_interrupt(config)
    if interrupt_value is None:
        raise HTTPException(status_code=500, detail="Erreur graphe : interruption attendue")

    return {
        "thread_id": thread_id,
        "status": "questioning",
        "question_index": 0,
        "question": interrupt_value,
        "total_questions": len(DIAGNOSTIC_QUESTIONS),
    }


@app.post("/sessions/start")
def sessions_start(req: StartRequest):
    """Alias de /consultation/start (conformité cahier des charges)."""
    return start_consultation(req)


@app.post("/consultation/answer")
def submit_answer(req: AnswerRequest):
    """Soumet la réponse du patient et reprend le graphe via Command(resume=)."""
    if req.thread_id not in sessions:
        raise HTTPException(status_code=404, detail="Session introuvable")

    config = {"configurable": {"thread_id": req.thread_id}}

    agentis_graph.invoke(Command(resume=req.answer), config=config)

    interrupt_value, state_values = _get_pending_interrupt(config)

    if interrupt_value is not None:
        diagnostic_summary = state_values.get("diagnostic_summary", "")

        if diagnostic_summary:
            
            sessions[req.thread_id]["status"] = "awaiting_physician"
            sessions[req.thread_id]["diagnostic_summary"] = diagnostic_summary
            sessions[req.thread_id]["interim_care"] = state_values.get("interim_care", "")
            return {
                "thread_id": req.thread_id,
                "status": "awaiting_physician",
                "diagnostic_summary": diagnostic_summary,
                "interim_care": state_values.get("interim_care", ""),
            }

        
        patient_answers = state_values.get("patient_answers", [])
        next_index = len(patient_answers)
        return {
            "thread_id": req.thread_id,
            "status": "questioning",
            "question_index": next_index,
            "question": interrupt_value,
            "total_questions": len(DIAGNOSTIC_QUESTIONS),
        }

    raise HTTPException(status_code=500, detail="État graphe inattendu après réponse")


@app.post("/consultation/resume")
def resume_consultation(req: ResumeRequest):
    """Reprend la consultation après la revue du médecin via Command(resume=)."""
    if req.thread_id not in sessions:
        raise HTTPException(status_code=404, detail="Session introuvable")

    config = {"configurable": {"thread_id": req.thread_id}}

    agentis_graph.invoke(Command(resume=req.physician_treatment), config=config)

    state = agentis_graph.get_state(config)
    state_values = state.values if state else {}

    sessions[req.thread_id]["status"] = "completed"

    return {
        "thread_id": req.thread_id,
        "status": "completed",
        "final_report": state_values.get("final_report", ""),
    }


@app.get("/consultation/{thread_id}")
def get_consultation(thread_id: str):
    """Retourne l'état courant d'une consultation."""
    if thread_id not in sessions:
        raise HTTPException(status_code=404, detail="Session introuvable")

    config = {"configurable": {"thread_id": thread_id}}
    state = agentis_graph.get_state(config)

    return {
        "thread_id": thread_id,
        "session": sessions[thread_id],
        "state": state.values if state else {},
    }


@app.get("/consultations/pending")
def get_pending_consultations():
    """Retourne tous les dossiers en attente de validation médecin."""
    pending = []
    for thread_id, session in sessions.items():
        if session.get("status") == "awaiting_physician":
            pending.append({
                "thread_id": thread_id,
                "patient_case": session.get("patient_case", ""),
                "diagnostic_summary": session.get("diagnostic_summary", ""),
                "interim_care": session.get("interim_care", ""),
                "status": session.get("status", ""),
            })
    return {"pending": pending, "count": len(pending)}


@app.get("/consultation/{thread_id}/report")
def get_report(thread_id: str):
    """Retourne le rapport final d'une consultation."""
    if thread_id not in sessions:
        raise HTTPException(status_code=404, detail="Session introuvable")

    config = {"configurable": {"thread_id": thread_id}}
    state = agentis_graph.get_state(config)

    if not state or not state.values.get("final_report"):
        raise HTTPException(status_code=404, detail="Rapport non disponible")

    return {
        "thread_id": thread_id,
        "final_report": state.values.get("final_report"),
    }
