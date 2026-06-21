"""Tests d'intégration pour le MCP server (recommend_care)."""
import sys
import os
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'mcp_server'))
from server import app as mcp_app

client = TestClient(mcp_app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_list_tools():
    r = client.get("/tools")
    assert r.status_code == 200
    tools = r.json()["tools"]
    names = [t["name"] for t in tools]
    assert "recommend_care" in names


def test_recommend_care_urgent_chest_pain():
    r = client.post("/tools/recommend_care", json={"symptoms": "douleur thoracique intense"})
    assert r.status_code == 200
    data = r.json()
    assert data["urgency_level"] == "URGENT"
    assert "CONSULTATION URGENTE" in data["recommendation"].upper() or "urgence" in data["recommendation"].lower()


def test_recommend_care_urgent_breathing():
    r = client.post("/tools/recommend_care", json={"symptoms": "difficulté respiratoire depuis ce matin"})
    assert r.status_code == 200
    assert r.json()["urgency_level"] == "URGENT"


def test_recommend_care_moderate_fever():
    r = client.post("/tools/recommend_care", json={"symptoms": "fièvre depuis hier"})
    assert r.status_code == 200
    assert r.json()["urgency_level"] == "MODÉRÉ"


def test_recommend_care_light_cough():
    r = client.post("/tools/recommend_care", json={"symptoms": "légère toux"})
    assert r.status_code == 200
    assert r.json()["urgency_level"] == "LÉGER"


def test_recommend_care_contains_disclaimer():
    """Toutes les recommandations mentionnent le disclaimer."""
    r = client.post("/tools/recommend_care", json={"symptoms": "fatigue"})
    assert r.status_code == 200
    assert "ne remplace pas" in r.json()["recommendation"].lower()


def test_recommend_care_response_structure():
    r = client.post("/tools/recommend_care", json={"symptoms": "maux de tête"})
    assert r.status_code == 200
    data = r.json()
    assert "recommendation" in data
    assert "urgency_level" in data
    assert data["urgency_level"] in ["URGENT", "MODÉRÉ", "LÉGER"]
