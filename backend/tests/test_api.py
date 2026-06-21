"""Tests d'intégration pour l'API FastAPI Agentis."""
import pytest
from unittest.mock import MagicMock
from fastapi.testclient import TestClient

from app.api import app, sessions

client = TestClient(app)


@pytest.fixture(autouse=True)
def clear_sessions():
    """Vide le dict sessions avant chaque test."""
    sessions.clear()
    yield
    sessions.clear()


@pytest.fixture
def mock_graph(monkeypatch):
    """Remplace agentis_graph par un mock dans le module api."""
    import app.api as api_module
    mock = MagicMock()
    monkeypatch.setattr(api_module, "agentis_graph", mock)
    return mock


def _make_interrupt_mock(question: str, state_values: dict = None):
    """Helper : crée un mock de get_state() avec un interrupt."""
    mock_interrupt = MagicMock()
    mock_interrupt.value = question

    mock_task = MagicMock()
    mock_task.interrupts = [mock_interrupt]

    mock_state = MagicMock()
    mock_state.tasks = [mock_task]
    mock_state.values = state_values or {}
    return mock_state



def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"
    assert "Agentis" in data["service"]



def test_get_consultation_not_found():
    r = client.get("/consultation/nonexistent-id")
    assert r.status_code == 404


def test_get_report_not_found():
    r = client.get("/consultation/nonexistent-id/report")
    assert r.status_code == 404


def test_answer_session_not_found():
    r = client.post("/consultation/answer", json={"thread_id": "bad-id", "answer": "oui"})
    assert r.status_code == 404


def test_resume_session_not_found():
    r = client.post("/consultation/resume", json={"thread_id": "bad-id", "physician_treatment": "repos"})
    assert r.status_code == 404



def test_pending_consultations_empty():
    r = client.get("/consultations/pending")
    assert r.status_code == 200
    data = r.json()
    assert data["count"] == 0
    assert data["pending"] == []


def test_pending_consultations_shows_awaiting():
    sessions["test-123"] = {
        "thread_id": "test-123",
        "patient_case": "fièvre",
        "diagnostic_summary": "Syndrome grippal",
        "interim_care": "Repos",
        "status": "awaiting_physician",
    }
    r = client.get("/consultations/pending")
    assert r.status_code == 200
    data = r.json()
    assert data["count"] == 1
    assert data["pending"][0]["thread_id"] == "test-123"


def test_pending_hides_completed_sessions():
    sessions["done-456"] = {"status": "completed", "thread_id": "done-456"}
    r = client.get("/consultations/pending")
    assert r.status_code == 200
    assert r.json()["count"] == 0



def test_start_consultation(mock_graph):
    mock_graph.get_state.return_value = _make_interrupt_mock(
        "Quels sont vos symptômes principaux ?"
    )
    r = client.post("/consultation/start", json={"patient_case": "J'ai de la fièvre"})
    assert r.status_code == 200
    data = r.json()
    assert "thread_id" in data
    assert data["status"] == "questioning"
    assert data["question_index"] == 0
    assert data["question"] == "Quels sont vos symptômes principaux ?"
    assert data["total_questions"] == 5


def test_sessions_start_alias(mock_graph):
    """/sessions/start doit se comporter comme /consultation/start."""
    mock_graph.get_state.return_value = _make_interrupt_mock("Avez-vous de la fièvre ?")
    r = client.post("/sessions/start", json={"patient_case": "toux"})
    assert r.status_code == 200
    assert r.json()["status"] == "questioning"



def test_submit_answer_next_question(mock_graph):
    sessions["thread-abc"] = {"status": "questioning", "patient_case": "toux"}
    mock_graph.get_state.return_value = _make_interrupt_mock(
        "Avez-vous de la fièvre ?",
        state_values={"patient_answers": ["Toux sèche depuis 3 jours"]}
    )
    r = client.post("/consultation/answer", json={"thread_id": "thread-abc", "answer": "Toux sèche"})
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "questioning"
    assert data["question_index"] == 1
    assert data["question"] == "Avez-vous de la fièvre ?"


def test_submit_answer_awaiting_physician(mock_graph):
    sessions["thread-abc"] = {"status": "questioning", "patient_case": "toux"}
    mock_graph.get_state.return_value = _make_interrupt_mock(
        "=== REVUE MÉDECIN REQUISE ===",
        state_values={
            "patient_answers": ["r1", "r2", "r3", "r4", "r5"],
            "diagnostic_summary": "Syndrome grippal léger",
            "interim_care": "Repos recommandé",
        }
    )
    r = client.post("/consultation/answer", json={"thread_id": "thread-abc", "answer": "Pas de fièvre"})
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "awaiting_physician"
    assert data["diagnostic_summary"] == "Syndrome grippal léger"
    assert data["interim_care"] == "Repos recommandé"
    assert sessions["thread-abc"]["status"] == "awaiting_physician"
