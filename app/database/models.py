from datetime import datetime
from typing import Optional
from sqlalchemy import (
    Column,
    String,
    Text,
    Integer,
    Float,
    DateTime,
    Boolean,
    ForeignKey,
    JSON
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

class ProjectRun(Base):
    __tablename__ = "project_runs"

    id = Column(String(36), primary_key=True)
    title = Column(String(255), nullable=False)
    requirement = Column(Text, nullable=False)
    status = Column(String(50), default="PENDING")  # PENDING, RUNNING, COMPLETED, FAILED, HEALED
    spec = Column(JSON, nullable=True)
    execution_mode = Column(String(20), default="docker")
    iterations_used = Column(Integer, default=0)
    total_tests_passed = Column(Integer, default=0)
    total_tests_failed = Column(Integer, default=0)
    zip_path = Column(String(500), nullable=True)
    pdf_report_path = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    artifacts = relationship("GeneratedArtifact", back_populates="run", cascade="all, delete-orphan")
    test_executions = relationship("TestExecution", back_populates="run", cascade="all, delete-orphan")
    bug_diagnostics = relationship("BugDiagnostic", back_populates="run", cascade="all, delete-orphan")

class GeneratedArtifact(Base):
    __tablename__ = "generated_artifacts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String(36), ForeignKey("project_runs.id"), nullable=False)
    file_path = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)
    file_type = Column(String(50), default="source")  # source, test, doc, config
    iteration = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    run = relationship("ProjectRun", back_populates="artifacts")

class TestExecution(Base):
    __tablename__ = "test_executions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String(36), ForeignKey("project_runs.id"), nullable=False)
    iteration = Column(Integer, default=0)
    passed_count = Column(Integer, default=0)
    failed_count = Column(Integer, default=0)
    error_count = Column(Integer, default=0)
    duration_seconds = Column(Float, default=0.0)
    exit_code = Column(Integer, default=0)
    stdout = Column(Text, default="")
    stderr = Column(Text, default="")
    raw_output = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    run = relationship("ProjectRun", back_populates="test_executions")

class BugDiagnostic(Base):
    __tablename__ = "bug_diagnostics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String(36), ForeignKey("project_runs.id"), nullable=False)
    iteration = Column(Integer, default=0)
    error_type = Column(String(100), default="Unknown")
    stack_trace = Column(Text, default="")
    root_cause = Column(Text, default="")
    predicted_severity = Column(String(50), default="Medium")  # Critical, High, Medium, Low
    severity_confidence = Column(Float, default=0.0)
    proposed_fix = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    run = relationship("ProjectRun", back_populates="bug_diagnostics")

class KnowledgeDocument(Base):
    __tablename__ = "knowledge_documents"

    id = Column(Integer, primary_key=True, autoincrement=True)
    filename = Column(String(255), nullable=False)
    file_type = Column(String(50), nullable=False)  # pdf, docx, txt, code, json
    chunk_index = Column(Integer, default=0)
    content = Column(Text, nullable=False)
    metadata_json = Column(JSON, nullable=True)
    embedding = Column(JSON, nullable=True)  # List of floats
    created_at = Column(DateTime, default=datetime.utcnow)
