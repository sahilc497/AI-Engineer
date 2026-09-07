import io
import zipfile
import logging
from pathlib import Path
from typing import Dict, Any, Optional
from app.reporting.pdf_generator import ProjectReportPDF
from app.reporting.docs_generator import DocumentationGenerator
from app.config import settings

logger = logging.getLogger("app.reporting.packager")

class ProjectPackager:
    """
    Assembles source code, tests, docs, and the PDF report into a downloadable ZIP archive.
    """

    @staticmethod
    def create_package(run_data: Dict[str, Any]) -> Dict[str, str]:
        run_id = str(run_data.get("run_id", "run"))
        spec = run_data.get("spec", {})
        proj_name = spec.get("project_name", "project")

        run_dir = settings.runs_path / run_id
        run_dir.mkdir(parents=True, exist_ok=True)

        # 1. Generate PDF Report
        pdf_path = run_dir / f"{proj_name}_report.pdf"
        try:
            ProjectReportPDF.generate(run_data, pdf_path)
        except Exception as e:
            logger.error(f"Failed to generate PDF report: {e}")
            pdf_path.write_bytes(b"%PDF-1.4 Empty Report Fallback")

        # 2. Generate Documentation
        readme_content = DocumentationGenerator.generate_readme(spec, run_data.get("requirement", ""))
        install_content = DocumentationGenerator.generate_installation(spec)
        env_content = DocumentationGenerator.generate_env_example()

        # 3. Create ZIP archive
        zip_path = run_dir / f"{proj_name}.zip"
        source_files = run_data.get("source_code", {})
        test_files = run_data.get("test_code", {})

        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zip_file:
            # Add source files
            for path, code in source_files.items():
                zip_file.writestr(path, code)

            # Add test files
            for path, code in test_files.items():
                zip_file.writestr(path, code)

            # Add docs
            zip_file.writestr("README.md", readme_content)
            zip_file.writestr("INSTALLATION.md", install_content)
            zip_file.writestr(".env.example", env_content)

            # Add pytest.ini
            pytest_ini = "[pytest]\npythonpath = .\ntestpaths = tests\n"
            zip_file.writestr("pytest.ini", pytest_ini)

            # Add PDF report into the ZIP
            if pdf_path.exists():
                zip_file.write(pdf_path, arcname=f"PROJECT_REPORT.pdf")

        logger.info(f"Packaged project archive at {zip_path}")
        return {
            "zip_path": str(zip_path),
            "pdf_report_path": str(pdf_path)
        }
