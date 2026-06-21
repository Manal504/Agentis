"""Tests unitaires pour le Supervisor node."""
import pytest
from app.nodes.supervisor import supervisor_node


def test_routes_to_diagnostic_when_empty():
    """Sans aucune donnée → Diagnostic Agent."""
    result = supervisor_node({})
    assert result["next"] == "diagnostic_agent"


def test_routes_to_diagnostic_when_only_case():
    """Cas patient fourni mais pas encore de synthèse → Diagnostic Agent."""
    result = supervisor_node({"patient_case": "fièvre depuis 3 jours"})
    assert result["next"] == "diagnostic_agent"


def test_routes_to_physician_when_diagnostic_done():
    """Synthèse clinique produite → Physician Review."""
    result = supervisor_node({"diagnostic_summary": "Symptômes respiratoires"})
    assert result["next"] == "physician_review"


def test_routes_to_report_when_treatment_given():
    """Traitement médecin fourni → Report Agent."""
    result = supervisor_node({
        "diagnostic_summary": "Symptômes respiratoires",
        "physician_treatment": "Repos et paracétamol",
    })
    assert result["next"] == "report_agent"


def test_routes_to_finish_when_report_done():
    """Rapport généré → FINISH."""
    result = supervisor_node({
        "diagnostic_summary": "Synthèse",
        "physician_treatment": "Traitement",
        "final_report": "Rapport complet...",
    })
    assert result["next"] == "FINISH"


def test_state_preserved():
    """Les données existantes dans le state sont conservées."""
    state = {"patient_case": "toux", "interim_care": "Repos"}
    result = supervisor_node(state)
    assert result["patient_case"] == "toux"
    assert result["interim_care"] == "Repos"


def test_final_report_takes_priority():
    """Le rapport final a priorité sur physician_treatment et diagnostic_summary."""
    result = supervisor_node({
        "diagnostic_summary": "x",
        "physician_treatment": "y",
        "final_report": "rapport",
    })
    assert result["next"] == "FINISH"
