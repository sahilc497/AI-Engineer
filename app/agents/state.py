from typing import TypedDict, List, Dict, Any, Optional

class AgentState(TypedDict):
    """
    Shared state across all nodes in the LangGraph multi-agent pipeline.
    """
    run_id: str
    requirement: str
    spec: Dict[str, Any]
    rag_context: List[Dict[str, Any]]
    source_code: Dict[str, str]
    test_code: Dict[str, str]
    review_results: Dict[str, Any]
    execution_result: Dict[str, Any]
    root_cause_analysis: Dict[str, Any]
    bug_severity: Dict[str, Any]
    repair_iteration: int
    max_repair_iterations: int
    repair_history: List[Dict[str, Any]]
    status: str
    logs: List[str]
    report_pdf_path: Optional[str]
    zip_path: Optional[str]
