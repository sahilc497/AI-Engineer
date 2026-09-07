-- =============================================================================
-- Multi-Agent AI System: Supabase PostgreSQL & pgvector Schema
-- Execute in the Supabase SQL Editor if setting up manually
-- =============================================================================

-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Table for Project Runs
CREATE TABLE IF NOT EXISTS project_runs (
    id VARCHAR(36) PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    requirement TEXT NOT NULL,
    status VARCHAR(50) DEFAULT 'PENDING',
    spec JSONB,
    execution_mode VARCHAR(20) DEFAULT 'docker',
    iterations_used INT DEFAULT 0,
    total_tests_passed INT DEFAULT 0,
    total_tests_failed INT DEFAULT 0,
    zip_path VARCHAR(500),
    pdf_report_path VARCHAR(500),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now())
);

-- Table for Generated Source Artifacts
CREATE TABLE IF NOT EXISTS generated_artifacts (
    id SERIAL PRIMARY KEY,
    run_id VARCHAR(36) REFERENCES project_runs(id) ON DELETE CASCADE,
    file_path VARCHAR(255) NOT NULL,
    content TEXT NOT NULL,
    file_type VARCHAR(50) DEFAULT 'source',
    iteration INT DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now())
);

-- Table for Pytest Executions
CREATE TABLE IF NOT EXISTS test_executions (
    id SERIAL PRIMARY KEY,
    run_id VARCHAR(36) REFERENCES project_runs(id) ON DELETE CASCADE,
    iteration INT DEFAULT 0,
    passed_count INT DEFAULT 0,
    failed_count INT DEFAULT 0,
    error_count INT DEFAULT 0,
    duration_seconds FLOAT DEFAULT 0.0,
    exit_code INT DEFAULT 0,
    stdout TEXT,
    stderr TEXT,
    raw_output TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now())
);

-- Table for Bug Diagnostics and ML Severity
CREATE TABLE IF NOT EXISTS bug_diagnostics (
    id SERIAL PRIMARY KEY,
    run_id VARCHAR(36) REFERENCES project_runs(id) ON DELETE CASCADE,
    iteration INT DEFAULT 0,
    error_type VARCHAR(100) DEFAULT 'Unknown',
    stack_trace TEXT,
    root_cause TEXT,
    predicted_severity VARCHAR(50) DEFAULT 'Medium',
    severity_confidence FLOAT DEFAULT 0.0,
    proposed_fix TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now())
);

-- Table for RAG Knowledge Documents with pgvector
CREATE TABLE IF NOT EXISTS knowledge_documents (
    id SERIAL PRIMARY KEY,
    filename VARCHAR(255) NOT NULL,
    file_type VARCHAR(50) NOT NULL,
    chunk_index INT DEFAULT 0,
    content TEXT NOT NULL,
    metadata_json JSONB,
    embedding vector(1024), -- 1024 dimensions for Mistral mistral-embed
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now())
);

-- Cosine similarity index for fast RAG search
CREATE INDEX IF NOT EXISTS knowledge_documents_embedding_idx 
ON knowledge_documents 
USING ivfflat (embedding vector_cosine_ops)
WITH (lists = 100);
