from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from app.state import MedicalState
from app.nodes.supervisor import supervisor_node
from app.nodes.diagnostic_agent import diagnostic_agent_node
from app.nodes.physician_review import physician_review_node
from app.nodes.report_agent import report_agent_node

def route_supervisor(state: MedicalState) -> str:
    """
    Fonction de routage : lit state['next'] et
    retourne le nom du prochain node à exécuter.
    """
    return state.get("next", "FINISH")


def build_graph(checkpointer=None):
    """Construit et compile le graphe LangGraph Agentis.

    Sans checkpointer : compatible LangGraph Studio (la plateforme gère la persistance).
    Avec checkpointer : usage via API FastAPI (MemorySaver pour les interruptions).
    """

    builder = StateGraph(MedicalState)

    builder.add_node("supervisor", supervisor_node)
    builder.add_node("diagnostic_agent", diagnostic_agent_node)
    builder.add_node("physician_review", physician_review_node)
    builder.add_node("report_agent", report_agent_node)

    builder.set_entry_point("supervisor")

    builder.add_conditional_edges(
        "supervisor",
        route_supervisor,
        {
            "diagnostic_agent": "diagnostic_agent",
            "physician_review": "physician_review",
            "report_agent": "report_agent",
            "FINISH": END,
        }
    )

    builder.add_edge("diagnostic_agent", "supervisor")
    builder.add_edge("physician_review", "supervisor")
    builder.add_edge("report_agent", "supervisor")

    return builder.compile(checkpointer=checkpointer)

# Pour LangGraph Studio — sans checkpointer (la plateforme gère la persistance)
agentis_graph = build_graph()