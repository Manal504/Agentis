from langgraph.types import interrupt
from langchain_core.messages import AIMessage
from app.state import MedicalState


def physician_review_node(state: MedicalState) -> MedicalState:
    """
    Node Human-in-the-Loop.
    Le graphe se met en pause ici et attend
    que le médecin saisisse son traitement.
    """

    diagnostic_summary = state.get("diagnostic_summary", "")
    interim_care = state.get("interim_care", "")

    review_message = (
        f"=== REVUE MÉDECIN REQUISE ===\n\n"
        f"Synthèse clinique préliminaire :\n{diagnostic_summary}\n\n"
        f"Recommandation intermédiaire :\n{interim_care}\n\n"
        f"Veuillez indiquer votre traitement ou conduite à tenir :"
    )

    physician_input = interrupt(review_message)

    physician_treatment = str(physician_input)
   
    new_messages = list(state.get("messages", []))
    new_messages.append(
        AIMessage(content=f"[Physician Review]\nTraitement : {physician_treatment}")
    )
    
    return {
        **state,
        "messages": new_messages,
        "physician_treatment": physician_treatment,
    }