import os
import sys
import shutil
import tempfile
import asyncio
import logging
from pathlib import Path
from typing import Dict, Any
from app.sandbox.test_parser import PytestParser
from app.config import settings

logger = logging.getLogger("app.sandbox.local")

class LocalSandboxRunner:
    """
    Subprocess execution runner in an isolated directory.
    Serves as safe execution fallback when Docker Desktop daemon is not running.
    """

    async def run_tests(
        self,
        files: Dict[str, str],
        timeout_seconds: int = None
    ) -> Dict[str, Any]:
        timeout = timeout_seconds or settings.EXECUTION_TIMEOUT_SECONDS
        temp_dir = Path(tempfile.mkdtemp(prefix="ai_swe_local_"))

        try:
            # Write all files into temporary sandbox directory
            for rel_path, content in files.items():
                target_file = temp_dir / rel_path
                target_file.parent.mkdir(parents=True, exist_ok=True)
                target_file.write_text(content, encoding="utf-8")

            # Create minimal pytest.ini to avoid root contamination
            pytest_ini = temp_dir / "pytest.ini"
            if not pytest_ini.exists():
                pytest_ini.write_text(
                    "[pytest]\npythonpath = .\ntestpaths = tests\n",
                    encoding="utf-8"
                )

            python_exe = sys.executable

            # Sanitize environment
            env = os.environ.copy()
            env["PYTHONPATH"] = str(temp_dir)
            env["PYTHONDONTWRITEBYTECODE"] = "1"

            logger.info(f"Executing local sandbox pytest in {temp_dir} with {timeout}s timeout...")

            process = await asyncio.create_subprocess_exec(
                python_exe, "-m", "pytest", "-v", "--tb=short",
                cwd=str(temp_dir),
                env=env,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            try:
                stdout_bytes, stderr_bytes = await asyncio.wait_for(
                    process.communicate(),
                    timeout=timeout
                )
                stdout = stdout_bytes.decode("utf-8", errors="replace")
                stderr = stderr_bytes.decode("utf-8", errors="replace")
                exit_code = process.returncode
            except asyncio.TimeoutError:
                process.kill()
                await process.wait()
                stdout = ""
                stderr = f"Execution timed out after {timeout} seconds."
                exit_code = -1

            parsed = PytestParser.parse_output(stdout, stderr, exit_code)
            parsed["runner"] = "local"
            return parsed

        finally:
            # Cleanup temp directory
            try:
                shutil.rmtree(temp_dir, ignore_errors=True)
            except Exception as e:
                logger.warning(f"Error cleaning up temp directory {temp_dir}: {e}")
