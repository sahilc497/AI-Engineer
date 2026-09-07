import re
from typing import Dict, Any, List

class PytestParser:
    """
    Parses stdout/stderr of Pytest executions into structured test metrics and failure details.
    """

    @staticmethod
    def parse_output(stdout: str, stderr: str, exit_code: int) -> Dict[str, Any]:
        combined = f"{stdout}\n{stderr}"

        passed = 0
        failed = 0
        errors = 0
        duration = 0.0

        # Extract passed count
        passed_match = re.search(r"(\d+)\s+passed", combined)
        if passed_match:
            passed = int(passed_match.group(1))

        # Extract failed count
        failed_match = re.search(r"(\d+)\s+failed", combined)
        if failed_match:
            failed = int(failed_match.group(1))

        # Extract error count
        error_match = re.search(r"(\d+)\s+error", combined)
        if error_match:
            errors = int(error_match.group(1))

        # Extract duration
        duration_match = re.search(r"in\s+([\d\.]+)\s*s", combined)
        if duration_match:
            try:
                duration = float(duration_match.group(1))
            except ValueError:
                duration = 0.0

        # Extract individual failure summaries
        failures: List[Dict[str, str]] = []
        failure_blocks = re.findall(
            r"_{3,}\s*(.*?)\s*_{3,}(.*?)(?=\n_{3,}|\n={3,} short test summary|\Z)",
            combined,
            re.DOTALL
        )

        for test_name, trace in failure_blocks:
            clean_name = test_name.strip()
            clean_trace = trace.strip()
            # Extract exception line (usually last non-empty line with 'Error:' or 'assert')
            exc_line = "Test assertion failed"
            for line in reversed(clean_trace.splitlines()):
                line_s = line.strip()
                if "Error:" in line_s or line_s.startswith("E   ") or "AssertionError" in line_s:
                    exc_line = line_s.lstrip("E ").strip()
                    break

            failures.append({
                "test_name": clean_name,
                "error_message": exc_line,
                "traceback": clean_trace[:1500]  # truncate to prevent excessive token bloat
            })

        # Check if syntax error or collection failure occurred
        if exit_code != 0 and passed == 0 and failed == 0 and errors == 0:
            if "SyntaxError" in combined:
                errors = 1
                failures.append({
                    "test_name": "Collection/Syntax Phase",
                    "error_message": "SyntaxError in source or test code",
                    "traceback": combined[-1000:]
                })
            elif "ModuleNotFoundError" in combined or "ImportError" in combined:
                errors = 1
                failures.append({
                    "test_name": "Import Phase",
                    "error_message": "ImportError / ModuleNotFoundError",
                    "traceback": combined[-1000:]
                })
            else:
                errors = 1
                failures.append({
                    "test_name": "Execution Failure",
                    "error_message": f"Non-zero exit code {exit_code}",
                    "traceback": combined[-1000:]
                })

        return {
            "exit_code": exit_code,
            "passed": passed,
            "failed": failed,
            "errors": errors,
            "total": passed + failed + errors,
            "duration_seconds": duration,
            "success": exit_code == 0 and failed == 0 and errors == 0,
            "failures": failures,
            "stdout": stdout,
            "stderr": stderr
        }
