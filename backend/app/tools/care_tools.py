from langchain_core.tools import tool
from typing import Annotated


@tool
def check_red_flags(symptoms: Annotated[str, "Description des symptômes"]) -> dict:
    """
    Vérifie la présence de signes d'alerte dans les symptômes.
    Retourne un dictionnaire avec is_urgent et les flags détectés.
    """

  
    red_flags_keywords = {
        "douleur thoracique": "Douleur thoracique — risque cardiaque",
        "difficulté respiratoire": "Détresse respiratoire",
        "perte de conscience": "Perte de conscience",
        "paralysie": "Déficit neurologique",
        "confusion": "Confusion mentale",
        "saignement abondant": "Hémorragie",
        "fièvre > 40": "Hyperthermie sévère",
        "raideur nuque": "Suspicion méningite",
    }

    found_flags = []
    symptoms_lower = symptoms.lower()

  
    for keyword, description in red_flags_keywords.items():
        if keyword in symptoms_lower:
            found_flags.append(description)

  
    return {
        "is_urgent": len(found_flags) > 0,
        "flags": found_flags,
        "message": (
            "⚠️ Signes d'alerte détectés : " + ", ".join(found_flags)
            if found_flags
            else "Aucun signe d'alerte immédiat détecté."
        )
    }