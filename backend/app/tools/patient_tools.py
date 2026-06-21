from langchain_core.tools import tool
from typing import Annotated



DIAGNOSTIC_QUESTIONS = [
    "Quels sont vos symptômes principaux et depuis combien de temps ?",
    "Avez-vous de la fièvre ? Si oui, quelle température ?",
    "Avez-vous des antécédents médicaux ou des allergies connues ?",
    "Prenez-vous des médicaments en ce moment ?",
    "Avez-vous des symptômes alarmants comme des difficultés respiratoires, douleurs thoraciques ou perte de conscience ?",
]


@tool
def ask_patient(question_index: Annotated[int, "Index de la question (0 à 4)"]) -> str:
    """Retourne la question à poser au patient selon l'index donné."""
    if 0 <= question_index < len(DIAGNOSTIC_QUESTIONS):
        return DIAGNOSTIC_QUESTIONS[question_index]
    return "Toutes les questions ont été posées."


@tool
def get_all_questions() -> list:
    """Retourne la liste complète des 5 questions diagnostiques."""
    return DIAGNOSTIC_QUESTIONS