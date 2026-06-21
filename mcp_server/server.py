from fastapi import FastAPI
from pydantic import BaseModel
import uvicorn

app = FastAPI(
    title="Agentis MCP Server",
    description="Serveur MCP de recommandation de soins",
    version="1.0.0"
)

class CareRequest(BaseModel):
    symptoms: str

class CareResponse(BaseModel):
    recommendation: str
    urgency_level: str


RED_FLAGS = {
    "douleur thoracique": "URGENT",
    "difficulté respiratoire": "URGENT",
    "perte de conscience": "URGENT",
    "paralysie": "URGENT",
    "raideur nuque": "URGENT",
    "saignement abondant": "URGENT",
    "fièvre > 40": "URGENT",
    "vomissements répétés": "MODÉRÉ",
    "fièvre": "MODÉRÉ",
    "douleur abdominale": "MODÉRÉ",
    "maux de tête": "LÉGER",
    "fatigue": "LÉGER",
    "toux": "LÉGER",
    "rhume": "LÉGER",
}

RECOMMENDATIONS = {
    "URGENT": (
        "⚠️ CONSULTATION URGENTE RECOMMANDÉE. "
        "Des signes d'alerte ont été détectés. "
        "Rendez-vous immédiatement aux urgences "
        "ou appelez le 15 (SAMU). "
        "Ce système ne remplace pas une consultation médicale."
    ),
    "MODÉRÉ": (
        "Consultation médicale recommandée dans les 24-48h. "
        "En attendant : repos, hydratation (1,5-2L/jour), "
        "surveillance de l'évolution des symptômes. "
        "En cas d'aggravation, consulter en urgence. "
        "Ce système ne remplace pas une consultation médicale."
    ),
    "LÉGER": (
        "Symptômes légers. "
        "Recommandations : repos, hydratation suffisante, "
        "alimentation légère. "
        "Surveiller l'évolution pendant 48-72h. "
        "Consulter un médecin si les symptômes persistent. "
        "Ce système ne remplace pas une consultation médicale."
    ),
}

@app.get("/health")
def health():
    return {"status": "ok", "service": "Agentis MCP Server"}


@app.get("/tools")
def list_tools():
    """Liste les outils disponibles sur ce MCP server."""
    return {
        "tools": [
            {
                "name": "recommend_care",
                "description": "Recommandation de soins selon les symptômes",
                "endpoint": "/tools/recommend_care",
                "method": "POST",
            }
        ]
    }


@app.post("/tools/recommend_care", response_model=CareResponse)
def recommend_care(req: CareRequest) -> CareResponse:
    """
    Outil principal du MCP server.
    Analyse les symptômes et retourne une recommandation de soins.
    """

    symptoms_lower = req.symptoms.lower()
    urgency = "LÉGER"

    for keyword, level in RED_FLAGS.items():
        if keyword in symptoms_lower:
            if level == "URGENT":
                urgency = "URGENT"
                break
            elif level == "MODÉRÉ" and urgency != "URGENT":
                urgency = "MODÉRÉ"

    return CareResponse(
        recommendation=RECOMMENDATIONS[urgency],
        urgency_level=urgency,
    )


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001)