"""
Launch entry point for the Multi-Agent AI System.
Serves both Frontend (Jinja2 HTML/CSS) and Backend (FastAPI/LangGraph) together on http://localhost:8000.
"""
import sys
import uvicorn
from app.config import settings

if __name__ == "__main__":
    print("\n" + "="*70)
    print("  [*] Starting Multi-Agent AI System for Software Engineering & Testing")
    print("  [*] Web UI & API:  http://127.0.0.1:8000")
    print("  [*] LLM Provider:  Mistral AI")
    print("  [*] Sandbox Mode:  Docker / Isolated Subprocess Fallback")
    print("="*70 + "\n")

    reload_flag = "--reload" in sys.argv

    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=8000,
        reload=reload_flag,
        reload_dirs=["app"] if reload_flag else None
    )
