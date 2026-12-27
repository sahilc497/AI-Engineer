# 🤖 Autonomous Multi-Agent AI Software Engineer & Testing System

[![Python 3.10+](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![LangGraph](https://img.shields.io/badge/LangGraph-Multi--Agent%20StateGraph-orange.svg)](https://github.com/langchain-ai/langgraph)
[![Mistral AI](https://img.shields.io/badge/LLM-Mistral%20AI%20%7C%20Groq%20%7C%20OpenAI%20%7C%20Ollama-purple.svg)](https://mistral.ai)
[![Docker Sandbox](https://img.shields.io/badge/Sandbox-Docker%20Isolated%20Execution-2496ED.svg?logo=docker&logoColor=white)](https://www.docker.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

An enterprise-grade, fully autonomous **Multi-Agent Software Engineering & Testing Platform** built with **LangGraph**, **FastAPI**, and **Docker**. The platform accepts natural language requirements or documentation, autonomously analyzes specifications, retrieves domain knowledge via RAG, generates clean code and test suites, executes tests in a secure isolated sandbox, predicts bug severity with machine learning, and self-heals failing code through an automated repair loop.

---

## 🌟 Key Features

- 🧠 **Multi-Agent Orchestration (LangGraph)**: Specialized, state-driven agents collaborate sequentially and iteratively across the software lifecycle.
- 📚 **RAG Knowledge Ingestion**: Ingests requirements, design specs, and reference manuals (`PDF`, `DOCX`, `TXT`, `MD`) with semantic vector retrieval.
- ⚡ **Pluggable LLM Providers**: Built-in support for **Mistral AI** (`ministral-8b-latest`, `mistral-large-latest`), **Groq**, **OpenAI**, **Gemini**, **Ollama**, and an offline deterministic `mock` mode.
- 🛡️ **Isolated Execution Sandbox**: Executes code and tests inside locked-down **Docker containers** (or local isolated subprocess fallback) with memory (`512MB`), CPU (`1.0`), execution timeouts, and disabled network access.
- 🤖 **ML-Powered Bug Severity Classifier**: Custom Scikit-Learn TF-IDF + Random Forest model trained on software diagnostics to classify runtime bug severity (`Critical`, `High`, `Medium`, `Low`).
- 🔄 **Autonomous Self-Healing Loop**: If tests fail, the Root Cause Analyzer and Self-Healing agents diagnose stack traces, produce targeted code patches, and re-run sandbox tests up to configurable iterations (`MAX_REPAIR_ITERATIONS`).
- 📊 **Automated PDF Engineering Audit Reports**: Generates downloadable, publication-grade engineering audit reports (via ReportLab) detailing agent reasoning, static analysis findings, test execution matrices, and ML severity scores.
- 🗺️ **Interactive Project Diagrams (Mermaid.js)**: Deterministically parses generated Python code via `ast` to visualize **Runtime Execution Flow**, **Step-by-Step Internal Logic**, **Module Dependencies**, **Class & Module Structure**, and **Functional Overview** — downloadable as **SVG**, **PNG**, or **`ARCHITECTURE_DIAGRAM.md`** (also bundled in every project ZIP).
- 💻 **Modern Interactive Web Dashboard**: Dark-mode, glassmorphism UI built with Jinja2 and Tailwind/vanilla CSS for real-time progress monitoring, artifact inspection, and project history.

---

## 🏗️ Multi-Agent Architecture

```mermaid
flowchart TD
    Start([User Requirement / Doc Upload]) --> ReqAgent[Requirements Analyzer Agent]
    ReqAgent --> RAGAgent[RAG Knowledge Agent]
    RAGAgent --> CodeGen[Code Generator Agent]
    CodeGen --> CodeRev[Code Reviewer Agent\nRuff / Bandit / Quality]
    CodeRev --> TestGen[Test Generator Agent\nPytest Suite Creation]
    TestGen --> Sandbox[Isolated Sandbox Node\nDocker Container / Subprocess]
    
    Sandbox --> PassCheck{Tests Passed?}
    
    PassCheck -- Yes --> ReportGen[PDF Audit Report Generator]
    ReportGen --> Done([Completed Run])
    
    PassCheck -- No --> SeverityML[ML Bug Severity Classifier\nRandom Forest Model]
    SeverityML --> RCA[Root Cause Analyzer Agent]
    RCA --> Healing[Self-Healing Agent]
    
    Healing --> IterCheck{Iterations < MAX_REPAIR_ITERATIONS?}
    IterCheck -- Yes --> CodeGen
    IterCheck -- No --> ReportGen
```

### Agent Roles & Responsibilities

| Agent | Responsibility |
| :--- | :--- |
| **Requirements Analyzer** | Deconstructs user prompts into technical specs, acceptance criteria, edge cases, and architectural constraints. |
| **RAG Knowledge Agent** | Retrieves contextually relevant snippets from ingested domain documentation and technical guides. |
| **Code Generator** | Synthesizes production-grade, PEP-8 compliant Python modules based on specs and retrieved context. |
| **Code Reviewer** | Performs static analysis, security vulnerability scanning, and code hygiene assessments. |
| **Test Generator** | Generates exhaustive unit and integration tests using `pytest` covering happy paths, edge cases, and error handling. |
| **Sandbox Node** | Runs tests inside an unprivileged, resource-capped container (`ai-swe-sandbox:latest`) with no network access. |
| **Bug Severity ML** | Classifies failure stack traces into severity tiers using a pre-trained ML model. |
| **Root Cause Analyzer** | Analyzes pytest failures and logs to diagnose exact failure points and error causes. |
| **Self-Healing Agent** | Formulates targeted patches and feeds corrective prompts back into the Code Generator. |

---

## 📁 Project Structure

```
AI Engineer/
├── app/
│   ├── agents/               # LangGraph multi-agent implementation
│   │   ├── requirement_analyzer.py
│   │   ├── rag_knowledge.py
│   │   ├── code_generator.py
│   │   ├── code_reviewer.py
│   │   ├── test_generator.py
│   │   ├── sandbox_node.py
│   │   ├── bug_severity.py
│   │   ├── root_cause_analyzer.py
│   │   ├── self_healing.py
│   │   ├── state.py          # Shared AgentState schema
│   │   └── graph.py          # StateGraph compilation & edge routing
│   ├── database/             # Async database layer (Supabase / PostgreSQL / SQLite)
│   │   ├── connection.py
│   │   └── models.py
│   ├── llm/                  # Unified multi-provider LLM client
│   │   └── client.py
│   ├── ml/                   # ML Bug Severity Classifier
│   │   ├── dataset.py        # Synthetic training data generator
│   │   ├── severity_model.py # Random Forest + TF-IDF model
│   │   ├── train.py          # Model training pipeline
│   │   └── bug_severity_model.joblib
│   ├── rag/                  # Document ingestion & vector retrieval
│   │   ├── ingest.py
│   │   └── vector_store.py
│   ├── reporting/            # Automated PDF reports, docs, diagrams & ZIP packager
│   │   ├── diagram_generator.py
│   │   ├── docs_generator.py
│   │   ├── packager.py
│   │   └── pdf_generator.py
│   ├── sandbox/              # Sandbox execution runners
│   │   ├── docker_runner.py
│   │   ├── local_runner.py
│   │   └── test_parser.py
│   ├── web/                  # Web dashboard UI
│   │   ├── static/           # CSS, JavaScript, and assets
│   │   └── templates/        # Jinja2 HTML templates
│   ├── config.py             # Pydantic Settings management
│   └── main.py               # FastAPI application & endpoints
├── tests/                    # System and agent verification tests
│   ├── test_system.py
│   ├── test_mistral.py
│   └── test_e2e_agent.py
├── Dockerfile.sandbox        # Sandbox Docker image definition
├── requirements.txt          # Python dependencies
├── run.py                    # Server bootstrap script
├── start.bat                 # One-click Windows launcher
├── .env.example              # Environment variable template
├── .gitignore                # Production gitignore
└── README.md
```

---

## 🚀 Quick Start Guide

For complete step-by-step instructions (Windows, macOS, Linux, `.env` options, Docker sandbox setup, Project Diagrams usage, and troubleshooting), follow the **[Setup Guide](SETUP_GUIDE.md)**.

### Minimal Run Steps

```powershell
# 1. Clone and enter the repository
git clone https://github.com/sahilc497/AI-Engineer.git
cd AI-Engineer

# 2. Create virtual environment and install dependencies (Windows PowerShell)
python -m venv .venv
& ".venv\Scripts\pip.exe" install -r requirements.txt

# 3. Copy environment template and add your keys (or set LLM_PROVIDER=mock)
Copy-Item .env.example .env

# 4. Launch the server (or double-click start.bat)
& ".venv\Scripts\python.exe" run.py
```

Open **[http://127.0.0.1:8000](http://127.0.0.1:8000)** in your browser. See **[SETUP_GUIDE.md](SETUP_GUIDE.md)** for macOS/Linux commands, ML training, Docker image build, and troubleshooting.

---

## 🧪 Testing & Verification

Run automated test suites to ensure all subsystems (Database, ML model, Sandbox, PDF generation, LLM integration) are functioning:

```powershell
# Run full system tests
pytest tests/test_system.py -v -o asyncio_mode=auto

# Test LLM provider connectivity
pytest tests/test_mistral.py -v -s -o asyncio_mode=auto

# Run end-to-end multi-agent pipeline test
pytest tests/test_e2e_agent.py -v -s -o asyncio_mode=auto
```

---

## 📡 API Endpoints Overview

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Web dashboard home / project submission interface |
| `POST` | `/project/generate` | Trigger an autonomous multi-agent engineering workflow |
| `GET` | `/project/{run_id}` | Status, artifacts, and interactive **Project Diagram** viewer |
| `GET` | `/api/project/{run_id}/status` | JSON endpoint for live agent state & progress polling |
| `GET` | `/api/project/{run_id}/diagrams` | JSON endpoint returning all generated Mermaid diagrams and stats |
| `GET` | `/api/project/{run_id}/download/diagrams` | Download `ARCHITECTURE_DIAGRAM.md` containing all Mermaid diagrams |
| `GET` | `/api/project/{run_id}/download/pdf` | Download the generated PDF engineering audit report |
| `GET` | `/api/project/{run_id}/download/zip` | Download the packaged project ZIP archive |
| `GET` | `/history` | Project execution history and archive |
| `GET` | `/rag` | Document ingestion and knowledge base management |
| `POST` | `/api/rag/upload` | Ingest specifications (`PDF`, `DOCX`, `TXT`, `MD`, `JSON`, `PY`) |
| `GET` | `/health` | Service health check |

---

## 🛡️ Security & Sandbox Safety

- **Zero-Network Policy**: Docker containers are started with `--network none` to prevent untrusted generated code from exfiltrating data or making network requests.
- **Resource Constraints**: Hard caps on memory (`512MB`) and CPU quotas prevent runaway loops or denial-of-service.
- **Unprivileged User**: Code executes under a non-root unprivileged sandbox user (`UID 1000`).
- **Strict Secrets Management**: Secrets in `.env` are strictly excluded from git tracking via comprehensive `.gitignore` rules.

---

## 📄 License

This project is distributed under the [MIT License](LICENSE).
