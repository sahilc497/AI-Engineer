import os
import sys
import pytest
import asyncio
from pathlib import Path

# Add project root to sys.path
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from app.config import settings
from app.ml.severity_model import BugSeverityPredictor
from app.sandbox.local_runner import LocalSandboxRunner
from app.reporting.pdf_generator import ProjectReportPDF
from app.reporting.packager import ProjectPackager
from app.reporting.diagram_generator import DiagramGenerator
from app.database.connection import init_db

@pytest.mark.asyncio
async def test_database_initialization():
    """Verify database initialization without throwing errors."""
    await init_db()
    assert True

def test_ml_severity_model():
    """Verify ML model accurately classifies bug severity levels."""
    predictor = BugSeverityPredictor()

    # Critical bug signature
    res_crit = predictor.predict(
        error_type="SyntaxError",
        error_message="SyntaxError: invalid syntax in main.py line 12",
        stack_trace="File 'src/main.py', line 12, in <module>"
    )
    assert res_crit["predicted_severity"] in ["Critical", "High"]
    assert res_crit["confidence"] > 0.0

    # High bug signature
    res_high = predictor.predict(
        error_type="AssertionError",
        error_message="AssertionError: assert calculate_balance(100, -50) == 50; returned 150",
        stack_trace="File 'tests/test_main.py', line 24, in test_calc\nassert 150 == 50"
    )
    assert res_high["predicted_severity"] in ["High", "Critical", "Medium"]

@pytest.mark.asyncio
async def test_local_sandbox_runner_passing():
    """Verify local sandbox correctly runs passing test suite."""
    files = {
        "src/__init__.py": "",
        "src/calculator.py": "def add(a: int, b: int) -> int:\n    return a + b\n",
        "tests/__init__.py": "",
        "tests/test_calculator.py": "from src.calculator import add\n\ndef test_add():\n    assert add(2, 3) == 5\n"
    }

    runner = LocalSandboxRunner()
    result = await runner.run_tests(files=files, timeout_seconds=15)

    assert result["exit_code"] == 0
    assert result["passed"] == 1
    assert result["failed"] == 0
    assert result["success"] is True

@pytest.mark.asyncio
async def test_local_sandbox_runner_failing():
    """Verify local sandbox correctly catches test failure and parses details."""
    files = {
        "src/__init__.py": "",
        "src/calculator.py": "def add(a: int, b: int) -> int:\n    return a - b\n",
        "tests/__init__.py": "",
        "tests/test_calculator.py": "from src.calculator import add\n\ndef test_add():\n    assert add(2, 3) == 5\n"
    }

    runner = LocalSandboxRunner()
    result = await runner.run_tests(files=files, timeout_seconds=15)

    assert result["exit_code"] != 0
    assert result["failed"] >= 1
    assert result["success"] is False
    assert len(result["failures"]) >= 1
    assert "AssertionError" in result["failures"][0]["error_message"] or "test_add" in result["failures"][0]["test_name"]

def test_pdf_report_and_packager(tmp_path):
    """Verify PDF report generation and ZIP packaging."""
    mock_run_data = {
        "run_id": "test-run-123",
        "requirement": "Build an Automated Rate Limiter with Leaky Bucket Algorithm",
        "status": "COMPLETED",
        "spec": {
            "title": "Automated Rate Limiter",
            "project_name": "rate_limiter",
            "summary": "Token Bucket & Leaky Bucket Rate Limiter with client tracking.",
            "core_features": ["Token Bucket", "IP tracking", "Burst allowance"],
            "architecture_pattern": "Modular Service"
        },
        "source_code": {
            "src/__init__.py": "# package\n",
            "src/limiter.py": "class RateLimiter:\n    pass\n"
        },
        "test_code": {
            "tests/__init__.py": "# tests\n",
            "tests/test_limiter.py": "def test_limiter():\n    pass\n"
        },
        "review_results": {
            "quality_score": 94,
            "issues": []
        },
        "execution_result": {
            "passed": 4,
            "failed": 0,
            "errors": 0,
            "duration_seconds": 0.45,
            "exit_code": 0
        },
        "bug_severity": {
            "predicted_severity": "Low",
            "confidence": 0.95
        },
        "repair_history": []
    }

    res = ProjectPackager.create_package(mock_run_data)
    zip_p = Path(res["zip_path"])
    pdf_p = Path(res["pdf_report_path"])

    assert zip_p.exists()
    assert pdf_p.exists()
    assert zip_p.stat().st_size > 500
    assert pdf_p.stat().st_size > 1000

    import zipfile
    with zipfile.ZipFile(zip_p, "r") as zf:
        assert "ARCHITECTURE_DIAGRAM.md" in zf.namelist()

def test_diagram_generator():
    """Verify AST-based Mermaid diagram generation produces valid architecture, class, and overview diagrams."""
    spec = {
        "title": "Sample Task Service",
        "architecture_pattern": "Modular Service Layer",
        "core_features": ["Create Task", "List Tasks"],
        "edge_cases": ["Empty title", "Duplicate ID"]
    }
    source_code = {
        "src/__init__.py": "",
        "src/models.py": "class BaseModel:\n    pass\n\nclass Task(BaseModel):\n    title: str\n    def __init__(self, title: str):\n        self.title = title\n",
        "src/service.py": "from src.models import Task\n\ndef create_task(title: str) -> Task:\n    return Task(title)\n"
    }
    test_code = {
        "tests/__init__.py": "",
        "tests/test_service.py": "from src.service import create_task\n\ndef test_create():\n    assert create_task('a').title == 'a'\n"
    }

    diagrams = DiagramGenerator.generate_all(spec=spec, source_code=source_code, test_code=test_code)

    assert "sequenceDiagram" in diagrams["sequence"]
    assert "flowchart TD" in diagrams["logic_flow"]
    assert "flowchart LR" in diagrams["architecture"]
    assert "src/models.py" in diagrams["architecture"]
    assert "src/service.py" in diagrams["architecture"]
    assert "tests/test_service.py" in diagrams["architecture"]
    assert "classDiagram" in diagrams["class_diagram"]
    assert "class Task" in diagrams["class_diagram"]
    assert "BaseModel <|-- Task" in diagrams["class_diagram"]
    assert "create_task(title)" in diagrams["class_diagram"]
    assert "flowchart TD" in diagrams["overview"]
    assert "Create Task" in diagrams["overview"]
    assert diagrams["stats"]["source_modules"] == 3
    assert diagrams["stats"]["classes"] == 2
    assert diagrams["stats"]["functions"] == 1
    assert "```mermaid" in diagrams["markdown"]
