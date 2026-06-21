from langchain_core.tools import tool
from typing import Annotated
import httpx
import os


@tool
def recommend_interim_care(
    symptoms_summary: Annotated[str, "Résumé des symptômes du patient"]
) -> str:
    """
    Appelle le MCP server pour obtenir une recommandation
    de soins intermédiaire basée sur les symptômes du patient.
    """

    mcp_url = os.getenv("MCP_SERVER_URL", "http://localhost:8001")

    try:
       
        with httpx.Client(timeout=10.0) as client:
            response = client.post(
                f"{mcp_url}/tools/recommend_care",
                json={"symptoms": symptoms_summary}
            )
            response.raise_for_status()
            data = response.json()
            return data.get("recommendation", _fallback(symptoms_summary))

    except Exception:
        
        return _fallback(symptoms_summary)


def _fallback(symptoms: str) -> str:
    """Recommandation de secours si le MCP server est indisponible."""

    mots_urgents = [
        "douleur thoracique",
        "difficulté respiratoire",
        "perte de conscience",
        "paralysie",
        "saignement"
    ]

    symptoms_lower = symptoms.lower()

    for mot in mots_urgents:
        if mot in symptoms_lower:
            return (
                "⚠️ Signes d'alerte détectés. "
                "Consultation médicale urgente recommandée. "
                "Appelez le 15 (SAMU) si nécessaire. "
                "Ce système ne remplace pas une consultation médicale."
            )