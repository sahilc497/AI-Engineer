import logging
from typing import Dict, Any
from app.agents.state import AgentState
from app.sandbox.docker_runner import DockerSandboxRunner

logger = logging.getLogger("app.agents.sandbox_node")

class SandboxExecutionNode:
    """
    Node 6: Executes generated code and pytest test suite inside isolated Docker sandbox container.
    """

    def __init__(self):
        self.runner = DockerSandboxRunner()

    async def run(self, state: AgentState) -> Dict[str, Any]:
        source_code = state.get("source_code", {})
        test_code = state.get("test_code", {})
        iteration = state.get("repair_iteration", 0)

        # Merge all files to be executed inside container
        all_files = {**source_code, **test_code}

        state_logs = list(state.get("logs", []))
        runner_type = "Docker container" if self.runner.is_docker_available() else "isolated sandbox"
        state_logs.append(f"[SandboxNode] (Iteration {iteration}) Launching {runner_type} for {len(all_files)} files...")

        exec_result = await self.runner.run_tests(files=all_files)

        runner_used = exec_result.get("runner", "docker")
        passed = exec_result.get("passed", 0)
        failed = exec_result.get("failed", 0)
        errors = exec_result.get("errors", 0)
        duration = exec_result.get("duration_seconds", 0.0)

        status_msg = f"[SandboxNode] Completed via {runner_used.upper()} in {duration}s: {passed} passed, {failed} failed, {errors} errors."
        state_logs.append(status_msg)

        return {
            "execution_result": exec_result,
            "status": "SANDBOX_EXECUTED",
            "logs": state_logs
        }
