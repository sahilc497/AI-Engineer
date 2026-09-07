import os
import shutil
import tempfile
import asyncio
import logging
from pathlib import Path
from typing import Dict, Any
from app.sandbox.test_parser import PytestParser
from app.sandbox.local_runner import LocalSandboxRunner
from app.config import settings

logger = logging.getLogger("app.sandbox.docker")

class DockerSandboxRunner:
    """
    Isolated Docker container execution runner.
    Spins up an ephemeral container with strict resource limits and networking isolation.
    """

    def __init__(self):
        self.local_fallback = LocalSandboxRunner()

    _docker_cached_status = None

    def is_docker_available(self) -> bool:
        if DockerSandboxRunner._docker_cached_status is not None:
            return DockerSandboxRunner._docker_cached_status

        try:
            import docker
            client = docker.from_env(timeout=2)
            client.ping()
            DockerSandboxRunner._docker_cached_status = True
            return True
        except Exception:
            DockerSandboxRunner._docker_cached_status = False
            return False

    async def run_tests(
        self,
        files: Dict[str, str],
        timeout_seconds: int = None
    ) -> Dict[str, Any]:
        timeout = timeout_seconds or settings.EXECUTION_TIMEOUT_SECONDS

        # Check if Docker execution is requested and engine is available
        if settings.EXECUTION_MODE != "docker" or not self.is_docker_available():
            logger.info("Docker daemon not reachable or EXECUTION_MODE=local. Using local sandbox runner.")
            return await self.local_fallback.run_tests(files, timeout)

        import docker
        temp_dir = Path(tempfile.mkdtemp(prefix="ai_swe_docker_"))
        client = docker.from_env()
        container = None

        try:
            # Write all project and test files to temp mount directory
            for rel_path, content in files.items():
                target_file = temp_dir / rel_path
                target_file.parent.mkdir(parents=True, exist_ok=True)
                target_file.write_text(content, encoding="utf-8")

            pytest_ini = temp_dir / "pytest.ini"
            if not pytest_ini.exists():
                pytest_ini.write_text(
                    "[pytest]\npythonpath = .\ntestpaths = tests\n",
                    encoding="utf-8"
                )

            # Ensure image exists, fallback to standard python image if custom image not built
            image_name = settings.SANDBOX_IMAGE
            try:
                client.images.get(image_name)
            except docker.errors.ImageNotFound:
                image_name = "python:3.11-slim"
                logger.info(f"Sandbox image {settings.SANDBOX_IMAGE} not found locally. Using {image_name}.")

            # Windows container bind mounts work with absolute host path
            volumes = {
                str(temp_dir): {
                    "bind": "/sandbox",
                    "mode": "rw"
                }
            }

            logger.info(f"Starting Docker sandbox container ({image_name}) with {timeout}s timeout...")

            # Run container asynchronously via thread executor to avoid blocking event loop
            loop = asyncio.get_event_loop()

            def _run_container():
                nonlocal container
                container = client.containers.create(
                    image=image_name,
                    command=["pytest", "-v", "--tb=short"],
                    volumes=volumes,
                    working_dir="/sandbox",
                    network_mode=settings.SANDBOX_NETWORK,
                    mem_limit=f"{settings.EXECUTION_MEMORY_MB}m",
                    nano_cpus=int(settings.EXECUTION_CPUS * 1e9),
                    environment={"PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": "/sandbox"}
                )
                container.start()
                result = container.wait(timeout=timeout)
                logs = container.logs(stdout=True, stderr=True)
                exit_code = result.get("StatusCode", 0)
                return exit_code, logs.decode("utf-8", errors="replace")

            try:
                exit_code, output = await loop.run_in_executor(None, _run_container)
                parsed = PytestParser.parse_output(output, "", exit_code)
                parsed["runner"] = "docker"
                return parsed
            except Exception as e:
                logger.error(f"Container execution error: {e}")
                # Fallback to local execution if container failed
                return await self.local_fallback.run_tests(files, timeout)

        finally:
            if container is not None:
                try:
                    container.remove(force=True)
                except Exception as e:
                    logger.warning(f"Error removing container: {e}")
            try:
                shutil.rmtree(temp_dir, ignore_errors=True)
            except Exception:
                pass
