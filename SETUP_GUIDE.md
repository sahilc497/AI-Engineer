# Complete Setup Guide: How to Run on Another Laptop

Follow this step-by-step guide to set up and run this project on any new laptop (Windows, macOS, or Linux).

---

## 1. Prerequisites on the New Laptop

Make sure the new laptop has:
1. **Python 3.10, 3.11, or 3.12** installed:
   - Download from [python.org](https://www.python.org/downloads/)
   - **Crucial during installation on Windows**: Check the box **"Add Python to PATH"**.
2. **(Optional) Docker Desktop**:
   - If installed and running, code executes inside isolated Docker containers.
   - If not installed, the platform automatically runs in a secure local isolated subprocess.

---

## 2. Copy the Project Files

Copy the project folder to the new laptop (via USB drive, ZIP file, or Git).

> [!IMPORTANT]
> **DO NOT copy the `.venv` folder**. Virtual environments contain machine-specific binary paths and must be created fresh on the new laptop.

Ensure your folder contains:
```
AI Engineer/
├── app/
├── tests/
├── requirements.txt
├── Dockerfile.sandbox
├── run.py
├── start.bat
├── .env.example
└── .env
```

---

## 3. Step-by-Step Installation (Windows)

Open **PowerShell** or **Command Prompt** as Administrator / standard user, navigate to the project directory:

```powershell
cd "path\to\AI Engineer"
```

### Step 3.1: Create a Fresh Virtual Environment
```powershell
python -m venv .venv
```

### Step 3.2: Install Dependencies
```powershell
& ".venv\Scripts\pip.exe" install --upgrade pip
& ".venv\Scripts\pip.exe" install -r requirements.txt
```

### Step 3.3: Verify / Copy the `.env` Configuration File
Ensure you have a `.env` file in the project root. If you don't, copy `.env.example` to `.env`:
```powershell
Copy-Item .env.example .env
```
Ensure your `.env` contains your Mistral API key and Supabase credentials:
```ini
LLM_PROVIDER=mistral
MODEL_NAME=ministral-8b-latest
MISTRAL_API_KEY=your_mistral_api_key_here

SUPABASE_URL=your_supabase_url
SUPABASE_KEY=your_supabase_key
DATABASE_URL=postgresql+asyncpg://...
```

### Step 3.4: Train the ML Bug Severity Model (One-Time Setup)
```powershell
& ".venv\Scripts\python.exe" -m app.ml.train
```

---

## 4. Launch the System

### Option A: Via Batch File
In PowerShell:
```powershell
.\start.bat
```
*(In PowerShell, prefix with `.\`)*

Or simply **double-click** `start.bat` in Windows File Explorer!

### Option B: Via Python Directly
```powershell
& ".venv\Scripts\python.exe" run.py
```

### Option C: Via Uvicorn
```powershell
& ".venv\Scripts\python.exe" -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

---

## 5. Open the Web Application

Open any browser on the new laptop:
👉 **[http://localhost:8000](http://localhost:8000)**

---

## 6. Verifying the Setup on the New Laptop

Run the automated tests to ensure everything is operating properly:

```powershell
# Verify all components (Database, ML model, Sandbox, PDF report)
& ".venv\Scripts\python.exe" -m pytest tests/test_system.py -v -o asyncio_mode=auto

# Test Mistral API connectivity
& ".venv\Scripts\python.exe" -m pytest tests/test_mistral.py -v -s -o asyncio_mode=auto
```
