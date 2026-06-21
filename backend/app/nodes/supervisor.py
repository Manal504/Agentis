from app.state import MedicalState

def supervisor_node(state: MedicalState) -> MedicalState:
    """
    Le Supervisor regarde l'état actuel et décide
    quel agent appeler ensuite.
    """

    diagnostic_summary = state.get("diagnostic_summary", "")
    physician_treatment = state.get("physician_treatment", "")
    final_report = state.get("final_report", "")

    if final_report:
   
        next_step = "FINISH"

    elif physician_treatment:
       
        next_step = "report_agent"

    elif diagnostic_summary:
       
        next_step = "physician_review"

    else:
        
        next_step = "diagnostic_agent"

    return {**state, "next": next_step}