from langgraph.types import interrupt
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, AIMessage
from app.state import MedicalState
from app.tools.patient_tools import DIAGNOSTIC_QUESTIONS, ask_patient
from app.tools.mcp_client import recommend_interim_care
import os


def get_llm():
    return ChatOpenAI(
        model="deepseek-chat",
        api_key=os.getenv("DEEPSEEK_API_KEY"),
        base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
        temperature=0.3,
    )


def diagnostic_agent_node(state: MedicalState) -> MedicalState:
    """
    Agent de diagnostic :
    - Pose les 5 questions une à une via ask_patient + interrupt() (Human-in-the-Loop)
    - Génère une synthèse clinique préliminaire via DeepSeek
    - Obtient une recommandation intermédiaire via le MCP server
    """
    patient_case = state.get("patient_case", "")
    patient_answers = list(state.get("patient_answers", []))
    current_index = len(patient_answers)

    
    if current_index < len(DIAGNOSTIC_QUESTIONS):
        question = ask_patient.invoke({"question_index": current_index})
        answer = interrupt(question)
        patient_answers.append(str(answer))

        new_messages = list(state.get("messages", []))
        new_messages.append(AIMessage(content=f"[Q{current_index + 1}] {question}"))

        return {
            **state,
            "patient_answers": patient_answers,
            "messages": new_messages,
        }

  
    llm = get_llm()

    answers_text = "\n".join([
        f"Q{i+1}: {DIAGNOSTIC_QUESTIONS[i]}\nR{i+1}: {ans}"
        for i, ans in enumerate(patient_answers)
    ])

    prompt = f"""Tu es un agent d'orientation clinique préliminaire.
Tu ne fournis PAS de diagnostic définitif.
Tu produis uniquement une SYNTHÈSE CLINIQUE PRÉLIMINAIRE.

Cas patient initial : {patient_case}

Réponses aux questions diagnostiques :
{answers_text}

Produis une synthèse structurée avec :
1. Résumé des symptômes principaux
2. Éléments cliniques notables
3. Niveau d'urgence estimé (non urgent / à surveiller / urgent)
4. Orientation clinique préliminaire suggérée

Important : mentionne que ce système ne remplace pas une consultation médicale."""

    response = llm.invoke([SystemMessage(content=prompt)])
    diagnostic_summary = response.content

    symptoms_summary = f"{patient_case}\n{answers_text}"

    try:
        interim_care = recommend_interim_care.invoke(
            {"symptoms_summary": symptoms_summary}
        )
    except Exception:
        interim_care = (
            "Recommandations générales : repos, hydratation, "
            "surveillance des symptômes. "
            "Ce système ne remplace pas une consultation médicale."
        )

    new_messages = list(state.get("messages", []))
    new_messages.append(AIMessage(content=f"[Diagnostic Agent]\n{diagnostic_summary}"))

    return {
        **state,
        "messages": new_messages,
        "patient_answers": patient_answers,
        "diagnostic_summary": diagnostic_summary,
        "interim_care": interim_care,
        "question_count": len(patient_answers),
    }
