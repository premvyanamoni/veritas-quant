from typing import Annotated, TypedDict, List
import operator

class AgentState(TypedDict):
    ticker: str
    research_notes: Annotated[List[str],operator.add]
    feedback: str
    memo: str
    current_status: str
    loop_count: int
    compliance_issues: Annotated[List[str],operator.add]
    current_step: str
    final_demo: str
