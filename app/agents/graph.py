import logging
from typing import Dict, Any, Literal
from langgraph.graph import StateGraph, END
from app.agents.state import AgentState
from app.agents.requirement_analyzer import RequirementAnalyzerAgent
from app.agents.rag_knowledge import RAGKnowledgeAgent
from app.agents.code_generator import CodeGeneratorAgent
from app.agents.code_reviewer import CodeReviewerAgent
from app.agents.test_generator import TestGeneratorAgent
from app.agents.sandbox_node import SandboxExecutionNode
from app.agents.root_cause_analyzer import RootCauseAnalyzerAgent
from app.agents.bug_severity import BugSeverityAgent
from app.agents.self_healing import SelfHealingAgent
from app.reporting.packager import ProjectPackager
from app.config import settings

logger = logging.getLogger("app.agents.graph")

# Instantiate agent singletons
req_agent = RequirementAnalyzerAgent()
rag_agent = RAGKnowledgeAgent()
code_agent = CodeGeneratorAgent()
review_agent = CodeReviewerAgent()
test_agent = TestGeneratorAgent()
sandbox_node = SandboxExecutionNode()
rca_agent = RootCauseAnalyzerAgent()
severity_agent = BugSeverityAgent()
heal_agent = SelfHealingAgent()

async def node_finalize(state: AgentState) -> Dict[str, Any]:
    """
    Terminal node: Generates PDF Project Report, Documentation, and ZIP Package.
    """
    state_logs = list(state.get("logs", []))
    exec_res = state.get("execution_result", {})
    repairs = state.get("repair_history", [])

    passed = exec_res.get("passed", 0)
    failed = exec_res.get("failed", 0)
    is_success = exec_res.get("success", False)
    if is_success:
        final_status = "HEALED" if repairs else "COMPLETED"
    elif passed > failed:
        final_status = "PASSED"
    else:
        final_status = "FAILED"

    state_logs.append(f"[Finalizer] Packaging generated project and generating formal PDF report...")

    # Package files
    package_result = ProjectPackager.create_package({**state, "status": final_status})

    state_logs.append(f"[Finalizer] Generated downloadable ZIP: {package_result['zip_path']}")
    state_logs.append(f"[Finalizer] Generated academic PDF report: {package_result['pdf_report_path']}")
    state_logs.append(f"[Finalizer] Multi-Agent Workflow finished with status: [{final_status}].")

    return {
        "status": final_status,
        "zip_path": package_result["zip_path"],
        "report_pdf_path": package_result["pdf_report_path"],
        "logs": state_logs
    }

def should_repair_or_finish(state: AgentState) -> Literal["root_cause_analyzer", "finalize"]:
    exec_result = state.get("execution_result", {})
    iteration = state.get("repair_iteration", 0)
    max_iter = state.get("max_repair_iterations", settings.MAX_REPAIR_ITERATIONS)

    # If all tests passed with exit code 0, complete successfully
    if exec_result.get("success", False):
        logger.info("Sandbox tests passed successfully! Routing to finalizer.")
        return "finalize"

    # If tests failed but we still have repair iterations remaining, self-heal
    if iteration < max_iter:
        logger.info(f"Sandbox tests failed. Starting self-healing iteration {iteration + 1}/{max_iter}.")
        return "root_cause_analyzer"

    # Max repair attempts exhausted
    logger.warning(f"Max repair iterations ({max_iter}) reached without passing tests. Routing to finalizer.")
    return "finalize"

def build_workflow_graph() -> StateGraph:
    """
    Constructs the complete LangGraph StateGraph with conditional self-healing loops.
    """
    workflow = StateGraph(AgentState)

    # Add Nodes
    workflow.add_node("requirement_analyzer", req_agent.run)
    workflow.add_node("rag_knowledge", rag_agent.run)
    workflow.add_node("code_generator", code_agent.run)
    workflow.add_node("code_reviewer", review_agent.run)
    workflow.add_node("test_generator", test_agent.run)
    workflow.add_node("sandbox_executor", sandbox_node.run)
    workflow.add_node("root_cause_analyzer", rca_agent.run)
    workflow.add_node("bug_severity", severity_agent.run)
    workflow.add_node("self_healing", heal_agent.run)
    workflow.add_node("finalize", node_finalize)

    # Set Entry Point
    workflow.set_entry_point("requirement_analyzer")

    # Add Sequential Edges
    workflow.add_edge("requirement_analyzer", "rag_knowledge")
    workflow.add_edge("rag_knowledge", "code_generator")
    workflow.add_edge("code_generator", "code_reviewer")
    workflow.add_edge("code_reviewer", "test_generator")
    workflow.add_edge("test_generator", "sandbox_executor")

    # Add Conditional Edge from Sandbox Execution
    workflow.add_conditional_edges(
        "sandbox_executor",
        should_repair_or_finish,
        {
            "finalize": "finalize",
            "root_cause_analyzer": "root_cause_analyzer"
        }
    )

    # Self-Healing Pipeline
    workflow.add_edge("root_cause_analyzer", "bug_severity")
    workflow.add_edge("bug_severity", "self_healing")
    workflow.add_edge("self_healing", "sandbox_executor")  # Retest loop

    # Terminal Edge
    workflow.add_edge("finalize", END)

    return workflow.compile()

# Compile app graph
multi_agent_graph = build_workflow_graph()
