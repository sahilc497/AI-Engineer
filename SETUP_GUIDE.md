# Complete Setup Guide

Follow this step-by-step guide to set up, run, and verify the **Autonomous Multi-Agent AI Software Engineer & Testing System** on Windows, macOS, or Linux.

---

## 1. Prerequisites

1. **Python 3.10, 3.11, or 3.12**
   - Download from [python.org](https://www.python.org/downloads/)
   - **Windows:** During installation, check **"Add Python to PATH"**.
2. **Git** (to clone the repository)
3. **(Optional) Docker Desktop**
   - Recommended for isolated containerized test execution (`--network none`, CPU/memory caps).
   - If Docker is not installed or not running, the system automatically falls back to an isolated local subprocess runner.
4. **(Optional) Mistral AI API Key**
   - Needed for live LLM code/spec/test generation and embeddings.
   - Without a key, you can run offline in `mock` mode (`LLM_PROVIDER=mock`).

---

## 2. Clone or Copy the Project

```bash
git clone https://github.com/sahilc497/AI-Engineer.git
cd AI-Engineer
```

> [!IMPORTANT]
> If copying files manually between machines, **do not copy `.venv/`** (virtual environments contain machine-specific paths). **Never commit or share your real `.env` file** containing API keys or database credentials.

---

## 3. Create Virtual Environment & Install Dependencies

### Windows (PowerShell)
```powershell
python -m venv .venv
& ".venv\Scripts\pip.exe" install --upgrade pip
& ".venv\Scripts\pip.exe" install -r requirements.txt
```

### macOS / Linux
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

---

## 4. Configure Environment Variables

Copy `.env.example` to `.env`:

```powershell
# Windows (PowerShell)
Copy-Item .env.example .env
```

```bash
# macOS / Linux
cp .env.example .env
```

Edit `.env` according to your setup:

```ini
# LLM Provider: mistral | mock
LLM_PROVIDER=mistral
MODEL_NAME=ministral-8b-latest
MISTRAL_API_KEY=your_mistral_api_key_here

# Database (PostgreSQL / Supabase URI). Leave blank to use automatic local SQLite (.data/app.db).
DATABASE_URL=
SUPABASE_URL=
SUPABASE_KEY=

# Sandbox execution mode: docker | local
EXECUTION_MODE=docker
```

> [!TIP]
> For quick offline testing with no API key or database setup, set `LLM_PROVIDER=mock` and leave `DATABASE_URL=` blank.

---

## 5. Train the ML Bug Severity Model (One-Time)

The repository includes a pre-trained model at `app/ml/bug_severity_model.joblib`. To retrain it locally:

```powershell
# Windows (PowerShell)
& ".venv\Scripts\python.exe" -m app.ml.train
```

```bash
# macOS / Linux
python -m app.ml.train
```

---

## 6. Build the Docker Sandbox Image (Optional)

If you want containerized execution with Docker:

```bash
docker build -t ai-swe-sandbox:latest -f Dockerfile.sandbox .
```

If skipped, the system falls back to `python:3.11-slim` (when Docker is running) or to the isolated local subprocess runner.

---

## 7. Launch the Application

### Option A: One-Click Windows Launcher
```powershell
.\start.bat
```
*(Or double-click `start.bat` in Windows File Explorer.)*

### Option B: Python Entry Point
```powershell
# Windows (PowerShell)
& ".venv\Scripts\python.exe" run.py
```

```bash
# macOS / Linux
python run.py
```

Add `--reload` for development auto-reload:
```bash
python run.py --reload
```

### Option C: Uvicorn Directly
```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Open your browser at **[http://127.0.0.1:8000](http://127.0.0.1:8000)**.

---

## 8. Using Project Diagrams

Every generated project (and existing run in **Run History**) includes a **Project Diagram** tab powered by AST analysis and Mermaid.js:

1. **How It Works — Runtime Execution Flow** (`sequenceDiagram`): Caller interactions, validation error branches, state updates, and return values.
2. **Step-by-Step Internal Logic Flow** (`flowchart TD`): Actual checks, loops, assignments, and returns inside each core method/function.
3. **Module Dependency & Architecture Diagram** (`flowchart LR`): `src/`, `tests/`, import edges, and dependencies.
4. **Class & Module Structure Diagram** (`classDiagram`): Classes, attributes, methods, inheritance, and module functions.
5. **High-Level Functional Overview** (`flowchart TD`): Architecture pattern, features, implementation/QA counts, and edge cases.

Each diagram can be downloaded as **SVG**, **PNG** (2× dark-background export), copied as raw **Mermaid**, or downloaded together as **`ARCHITECTURE_DIAGRAM.md`** (also bundled inside the project ZIP).

---

## 9. Verify the Setup

Run the automated test suites:

```powershell
# Offline system suite (6 tests: DB init, ML model, sandbox pass/fail, PDF/ZIP packager, diagram generator)
& ".venv\Scripts\python.exe" -m pytest tests/test_system.py -v -o asyncio_mode=auto

# Live Mistral API connectivity test (requires MISTRAL_API_KEY)
& ".venv\Scripts\python.exe" -m pytest tests/test_mistral.py -v -s -o asyncio_mode=auto

# Full end-to-end multi-agent workflow test (requires LLM API access)
& ".venv\Scripts\python.exe" -m pytest tests/test_e2e_agent.py -v -s -o asyncio_mode=auto
```

On macOS / Linux, replace `& ".venv\Scripts\python.exe" -m pytest` with `pytest` inside your activated virtual environment.

---

## 10. Troubleshooting

- **Port `8000` already in use:** Stop the existing process or run Uvicorn on another port (`uvicorn app.main:app --port 8001`).
- **Docker daemon not running:** No action required — the runner automatically falls back to the local isolated subprocess sandbox.
- **Database connection fails:** Leave `DATABASE_URL` blank in `.env` (or ignore the startup fallback warning); the app automatically creates and uses `.data/app.db` (SQLite).
- **Updated UI/diagrams not showing:** Perform a hard refresh (`Ctrl + Shift + R`) in your browser to clear cached static JS/CSS.
- **Diagrams show raw text instead of graphics:** Mermaid.js loads from CDN (`cdn.jsdelivr.net`); if offline, the UI automatically displays the raw Mermaid source, which you can copy or download as `.md`.
