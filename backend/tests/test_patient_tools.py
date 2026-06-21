"""Tests unitaires pour les tools patient (ask_patient, get_all_questions)."""
import pytest
from app.tools.patient_tools import ask_patient, get_all_questions, DIAGNOSTIC_QUESTIONS


def test_diagnostic_questions_count():
    """Il doit y avoir exactement 5 questions."""
    assert len(DIAGNOSTIC_QUESTIONS) == 5


def test_ask_patient_returns_correct_question():
    """ask_patient retourne la bonne question selon l'index."""
    for i in range(5):
        result = ask_patient.invoke({"question_index": i})
        assert result == DIAGNOSTIC_QUESTIONS[i]


def test_ask_patient_first_question():
    """La première question concerne les symptômes principaux."""
    result = ask_patient.invoke({"question_index": 0})
    assert "symptômes" in result.lower()


def test_ask_patient_out_of_range():
    """Un index hors limites renvoie un message de fin."""
    result = ask_patient.invoke({"question_index": 10})
    assert "Toutes les questions" in result


def test_ask_patient_negative_index():
    """Un index négatif renvoie un message de fin."""
    result = ask_patient.invoke({"question_index": -1})
    assert "Toutes les questions" in result


def test_get_all_questions_returns_list():
    """get_all_questions retourne la liste complète."""
    result = get_all_questions.invoke({})
    assert isinstance(result, list)
    assert len(result) == 5


def test_get_all_questions_matches_constant():
    """Les questions retournées correspondent à la constante."""
    result = get_all_questions.invoke({})
    assert result == DIAGNOSTIC_QUESTIONS


def test_questions_are_strings():
    """Toutes les questions sont des chaînes non vides."""
    for q in DIAGNOSTIC_QUESTIONS:
        assert isinstance(q, str)
        assert len(q) > 0
