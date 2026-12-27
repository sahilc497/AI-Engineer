import uuid
import logging
import asyncio
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Request, Form, UploadFile, File, BackgroundTasks, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse, FileResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import select, desc

from app.config import settings
from app.database.connection import init_db, get_engine, AsyncSessionLocal
from app.database.models import ProjectRun, GeneratedArtifact, TestExecution, BugDiagnostic
from app.agents.graph import multi_agent_graph
from app.rag.ingest import IngestionPipeline
from app.rag.vector_store import VectorStore
from app.ml.severity_model import BugSeverityPredictor
from app.reporting.diagram_generator import DiagramGenerator

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("app.main")

app = FastAPI(
    title="Multi-Agent AI Software Engineering & Testing System",
    description="Autonomous LangGraph multi-agent platform for code generation, Docker sandbox testing, and ML self-healing.",
    version="1.0.0"
)

# Paths
BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "web" / "static"
TEMPLATES_DIR = BASE_DIR / "web" / "templates"

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

# In-memory execution state store for active runs
active_runs_state = {}

@app.on_event("startup")
async def on_startup():
    logger.info("Starting Multi-Agent AI System...")
    await init_db()
    # Ensure Bug Severity ML model is ready
    BugSeverityPredictor()
    logger.info("System startup complete. Ready for software engineering tasks.")

# =============================================================================
# HTML Template Routes
# =============================================================================

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"active_page": "index"}
    )

@app.get("/rag", response_class=HTMLResponse)
async def rag_page(request: Request):
    store = VectorStore()
    docs = await store.list_documents()
    return templates.TemplateResponse(
        request=request,
        name="rag.html",
        context={"active_page": "rag", "documents": docs}
    )

@app.get("/history", response_class=HTMLResponse)
async def history_page(request: Request):
    get_engine()
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(ProjectRun).order_by(desc(ProjectRun.created_at)).limit(50)
        )
        runs = result.scalars().all()

    return templates.TemplateResponse(
        request=request,
        name="history.html",
        context={"active_page": "history", "runs": runs}
    )

@app.get("/project/{run_id}", response_class=HTMLResponse)
async def project_page(request: Request, run_id: str):
    get_engine()
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(ProjectRun).where(ProjectRun.id == run_id)
        )
        project = result.scalar_one_or_none()

    if not project:
        raise HTTPException(status_code=404, detail="Project run not found")

    # Fetch artifacts, test execution, and diagnostics
    async with AsyncSessionLocal() as session:
        art_res = await session.execute(
            select(GeneratedArtifact).where(GeneratedArtifact.run_id == run_id)
        )
        artifacts = art_res.scalars().all()

        test_res = await session.execute(
            select(TestExecution).where(TestExecution.run_id == run_id).order_by(desc(TestExecution.iteration))
        )
        latest_execution = test_res.scalar_one_or_none()

        bug_res = await session.execute(
            select(BugDiagnostic).where(BugDiagnostic.run_id == run_id).order_by(desc(BugDiagnostic.iteration))
        )
        bug_diagnostic = bug_res.scalar_one_or_none()

    source_files = {a.file_path: a.content for a in artifacts if a.file_type == "source"}
    test_files = {a.file_path: a.content for a in artifacts if a.file_type == "test"}

    diagrams = DiagramGenerator.generate_all(
        spec=project.spec or {},
        source_code=source_files,
        test_code=test_files,
        title=project.title,
    )

    # Retrieve live memory logs if still running, or default logs
    run_state = active_runs_state.get(run_id, {})
    logs = run_state.get("logs", [f"Status: {project.status}"])
    repairs = run_state.get("repair_history", [])

    return templates.TemplateResponse(
        request=request,
        name="project.html",
        context={
            "project": project,
            "source_files": source_files,
            "test_files": test_files,
            "diagrams": diagrams,
            "latest_execution": latest_execution,
            "bug_diagnostic": bug_diagnostic,
            "logs": logs,
            "repairs": repairs,
            "active_page": "project"
        }
    )

# =============================================================================
# Multi-Agent Workflow Execution
# =============================================================================

async def execute_agent_workflow(run_id: str, requirement: str, execution_mode: str, max_iterations: int):
    logger.info(f"Starting async LangGraph workflow for run: {run_id}")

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
        "max_repair_iterations": max_iterations,
        "repair_history": [],
        "status": "RUNNING",
        "logs": [f"[Orchestrator] Multi-Agent execution initiated for run {run_id}."]
    }

    active_runs_state[run_id] = initial_state

    try:
        # Execute compiled LangGraph workflow asynchronously
        final_state = await multi_agent_graph.ainvoke(initial_state)
        active_runs_state[run_id] = final_state

        # Persist results to database
        get_engine()
        async with AsyncSessionLocal() as session:
            # Update ProjectRun
            res = await session.execute(select(ProjectRun).where(ProjectRun.id == run_id))
            proj = res.scalar_one_or_none()
            if proj:
                proj.status = final_state.get("status", "COMPLETED")
                proj.spec = final_state.get("spec", {})
                proj.zip_path = final_state.get("zip_path")
                proj.pdf_report_path = final_state.get("report_pdf_path")
                proj.iterations_used = final_state.get("repair_iteration", 0)

                exec_res = final_state.get("execution_result", {})
                proj.total_tests_passed = exec_res.get("passed", 0)
                proj.total_tests_failed = exec_res.get("failed", 0)

                # Persist Source and Test Artifacts
                for fpath, code in final_state.get("source_code", {}).items():
                    session.add(GeneratedArtifact(
                        run_id=run_id,
                        file_path=fpath,
                        content=code,
                        file_type="source"
                    ))

                for fpath, code in final_state.get("test_code", {}).items():
                    session.add(GeneratedArtifact(
                        run_id=run_id,
                        file_path=fpath,
                        content=code,
                        file_type="test"
                    ))

                # Persist Test Execution
                session.add(TestExecution(
                    run_id=run_id,
                    iteration=final_state.get("repair_iteration", 0),
                    passed_count=exec_res.get("passed", 0),
                    failed_count=exec_res.get("failed", 0),
                    error_count=exec_res.get("errors", 0),
                    duration_seconds=exec_res.get("duration_seconds", 0.0),
                    exit_code=exec_res.get("exit_code", 0),
                    stdout=exec_res.get("stdout", ""),
                    stderr=exec_res.get("stderr", ""),
                    raw_output=f"{exec_res.get('stdout', '')}\n{exec_res.get('stderr', '')}"
                ))

                # Persist Bug Diagnostics if any
                rca = final_state.get("root_cause_analysis", {})
                sev = final_state.get("bug_severity", {})
                if rca or sev:
                    session.add(BugDiagnostic(
                        run_id=run_id,
                        iteration=final_state.get("repair_iteration", 0),
                        error_type=rca.get("primary_error_type", "None"),
                        stack_trace=str(rca.get("root_causes", "")),
                        root_cause=rca.get("failure_summary", "No defects"),
                        predicted_severity=sev.get("predicted_severity", "Low"),
                        severity_confidence=sev.get("confidence", 1.0),
                        proposed_fix=str(final_state.get("repair_history", ""))
                    ))

                await session.commit()
                logger.info(f"Persisted multi-agent project results for {run_id} to database.")

    except Exception as e:
        logger.error(f"Fatal error in agent execution workflow ({run_id}): {e}", exc_info=True)
        active_runs_state[run_id]["status"] = "FAILED"
        active_runs_state[run_id]["logs"].append(f"[ERROR] Workflow halted: {str(e)}")

        get_engine()
        async with AsyncSessionLocal() as session:
            res = await session.execute(select(ProjectRun).where(ProjectRun.id == run_id))
            proj = res.scalar_one_or_none()
            if proj:
                proj.status = "FAILED"
                await session.commit()

@app.post("/project/generate")
async def generate_project(
    background_tasks: BackgroundTasks,
    requirement: str = Form(...),
    execution_mode: str = Form("docker"),
    max_iterations: int = Form(3)
):
    run_id = str(uuid.uuid4())
    title_sample = requirement.strip().split(".")[0][:60] or "AI Software Project"

    # Create Initial DB Entry
    get_engine()
    async with AsyncSessionLocal() as session:
        new_project = ProjectRun(
            id=run_id,
            title=title_sample,
            requirement=requirement,
            status="RUNNING",
            execution_mode=execution_mode
        )
        session.add(new_project)
        await session.commit()

    # Launch background agent workflow
    background_tasks.add_task(
        execute_agent_workflow,
        run_id=run_id,
        requirement=requirement,
        execution_mode=execution_mode,
        max_iterations=max_iterations
    )

    return RedirectResponse(url=f"/project/{run_id}", status_code=303)

# =============================================================================
# API Endpoints
# =============================================================================

@app.get("/api/project/{run_id}/status")
async def get_project_status(run_id: str):
    get_engine()
    async with AsyncSessionLocal() as session:
        res = await session.execute(select(ProjectRun).where(ProjectRun.id == run_id))
        proj = res.scalar_one_or_none()

    if not proj:
        return JSONResponse({"status": "NOT_FOUND"}, status_code=404)

    run_state = active_runs_state.get(run_id, {})
    return {
        "id": proj.id,
        "status": proj.status,
        "logs": run_state.get("logs", []),
        "passed": proj.total_tests_passed,
        "failed": proj.total_tests_failed,
        "iterations": proj.iterations_used
    }

@app.get("/api/project/{run_id}/download/zip")
async def download_project_zip(run_id: str):
    get_engine()
    async with AsyncSessionLocal() as session:
        res = await session.execute(select(ProjectRun).where(ProjectRun.id == run_id))
        proj = res.scalar_one_or_none()

    if not proj or not proj.zip_path or not Path(proj.zip_path).exists():
        raise HTTPException(status_code=404, detail="ZIP package not found or generation incomplete.")

    return FileResponse(
        path=proj.zip_path,
        filename=Path(proj.zip_path).name,
        media_type="application/zip"
    )

@app.get("/api/project/{run_id}/download/pdf")
async def download_project_pdf(run_id: str):
    get_engine()
    async with AsyncSessionLocal() as session:
        res = await session.execute(select(ProjectRun).where(ProjectRun.id == run_id))
        proj = res.scalar_one_or_none()

    if not proj or not proj.pdf_report_path or not Path(proj.pdf_report_path).exists():
        raise HTTPException(status_code=404, detail="PDF report not found or generation incomplete.")

    return FileResponse(
        path=proj.pdf_report_path,
        filename=Path(proj.pdf_report_path).name,
        media_type="application/pdf"
    )

@app.get("/api/project/{run_id}/diagrams")
async def get_project_diagrams(run_id: str):
    get_engine()
    async with AsyncSessionLocal() as session:
        res = await session.execute(select(ProjectRun).where(ProjectRun.id == run_id))
        proj = res.scalar_one_or_none()
        if not proj:
            raise HTTPException(status_code=404, detail="Project run not found")

        art_res = await session.execute(
            select(GeneratedArtifact).where(GeneratedArtifact.run_id == run_id)
        )
        artifacts = art_res.scalars().all()

    source_files = {a.file_path: a.content for a in artifacts if a.file_type == "source"}
    test_files = {a.file_path: a.content for a in artifacts if a.file_type == "test"}

    return DiagramGenerator.generate_all(
        spec=proj.spec or {},
        source_code=source_files,
        test_code=test_files,
        title=proj.title,
    )

@app.get("/api/project/{run_id}/download/diagrams")
async def download_project_diagrams(run_id: str):
    diagrams = await get_project_diagrams(run_id)
    return PlainTextResponse(
        content=diagrams["markdown"],
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="ARCHITECTURE_DIAGRAM_{run_id[:8]}.md"'}
    )

@app.post("/api/rag/upload")
async def upload_rag_document(
    file: UploadFile = File(...),
    category: Optional[str] = Form(None)
):
    content = await file.read()
    pipeline = IngestionPipeline()
    result = await pipeline.ingest_file(
        file_bytes=content,
        filename=file.filename,
        metadata={"category": category or "General Guideline"}
    )
    logger.info(f"Ingested RAG file: {result}")
    return RedirectResponse(url="/rag", status_code=303)

@app.get("/health")
async def health_check():
    return {
        "status": "HEALTHY",
        "llm_provider": settings.LLM_PROVIDER,
        "execution_mode": settings.EXECUTION_MODE,
        "database": "configured"
    }
