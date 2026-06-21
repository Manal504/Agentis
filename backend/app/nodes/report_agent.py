from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, AIMessage
from app.state import MedicalState
from app.tools.patient_tools import DIAGNOSTIC_QUESTIONS
from datetime import datetime
import os


def get_llm():
    return ChatOpenAI(
        model="deepseek-chat",
        api_key=os.getenv("DEEPSEEK_API_KEY"),
        base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
        temperature=0.2,
    )


def report_agent_node(state: MedicalState) -> MedicalState:

    llm = get_llm()

    patient_case = state.get("patient_case", "")
    patient_answers = state.get("patient_answers", [])
    diagnostic_summary = state.get("diagnostic_summary", "")
    interim_care = state.get("interim_care", "")
    physician_treatment = state.get("physician_treatment", "")

    now = datetime.now().strftime("%d/%m/%Y à %H:%M")


    if patient_answers:
        answers_text = "\n".join([
            f"  Q{i+1}: {DIAGNOSTIC_QUESTIONS[i] if i < len(DIAGNOSTIC_QUESTIONS) else '?'}\n  R: {ans}"
            for i, ans in enumerate(patient_answers)
        ])
    else:
        answers_text = "  Réponses non disponibles dans le state."

    prompt = f"""Génère un rapport final d'orientation clinique structuré.

Date : {now}

Cas patient initial :
{patient_case}

Entretien diagnostique :
{answers_text}

Synthèse clinique préliminaire :
{diagnostic_summary}

Recommandation intermédiaire :
{interim_care}

Traitement prescrit par le médecin :
{physician_treatment}

Structure ton rapport avec ces sections exactes :
1. INFORMATIONS GÉNÉRALES
2. CAS PATIENT INITIAL
3. ENTRETIEN DIAGNOSTIQUE
4. SYNTHÈSE CLINIQUE PRÉLIMINAIRE
5. RECOMMANDATION INTERMÉDIAIRE
6. TRAITEMENT / CONDUITE À TENIR
7. CONCLUSION

Termine OBLIGATOIREMENT par :
Ce système ne remplace pas une consultation médicale."""

    response = llm.invoke([SystemMessage(content=prompt)])
    final_report = response.content

    new_messages = list(state.get("messages", []))
    new_messages.append(
        AIMessage(content="[Report Agent] Rapport final généré avec succès.")
    )

    return {
        **state,
        "messages": new_messages,
        "final_report": final_report,
    }