import os
import sys
import pytest
import uuid
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from app.agents.graph import multi_agent_graph

@pytest.mark.asyncio
async def test_full_agent_workflow_e2e():
    run_id = f"test-e2e-{uuid.uuid4().hex[:8]}"
    requirement = "Create a robust Currency Converter service that converts between USD, EUR, and GBP with static exchange rates and handles negative values."

    initial_state = {
        "run_id": run_id,
        "requirement": requirement,
        "spec": {},
        "rag_context": [],
        "source_code": {},
        "test_code": {},
        "review_results": {},
        "execution_result": {},
        "root_cause_analysis": {},
        "bug_severity": {},
        "repair_iteration": 0,
        "max_repair_iterations": 2,
        "repair_history": [],
        "status": "RUNNING",
        "logs": [f"[Test] Starting E2E run {run_id}"]
    }

    print("\nExecuting multi-agent workflow...")
    final_state = await multi_agent_graph.ainvoke(initial_state)

    print(f"\nFinal Workflow Status: {final_state.get('status')}")
    print(f"Generated Source Files: {list(final_state.get('source_code', {}).keys())}")
    print(f"Generated Test Files: {list(final_state.get('test_code', {}).keys())}")
    print(f"Execution Result: {final_state.get('execution_result', {}).get('passed', 0)} passed, {final_state.get('execution_result', {}).get('failed', 0)} failed")
    print(f"ZIP Path: {final_state.get('zip_path')}")
    print(f"PDF Path: {final_state.get('report_pdf_path')}")

    assert final_state.get("status") in ["COMPLETED", "HEALED", "FAILED"]
    assert len(final_state.get("source_code", {})) > 0
    assert len(final_state.get("test_code", {})) > 0
    assert final_state.get("zip_path") is not None
    assert Path(final_state.get("zip_path")).exists()
    assert final_state.get("report_pdf_path") is not None
    assert Path(final_state.get("report_pdf_path")).exists()
