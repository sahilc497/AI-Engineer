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
