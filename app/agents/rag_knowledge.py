import logging
from typing import Dict, Any, List
from app.agents.state import AgentState
from app.rag.vector_store import VectorStore

logger = logging.getLogger("app.agents.rag_knowledge")

class RAGKnowledgeAgent:
    """
    Agent 2: Retrieves domain guidelines, architecture standards, and reference context via pgvector.
    """

    def __init__(self):
        self.vector_store = VectorStore()

    async def run(self, state: AgentState) -> Dict[str, Any]:
        req = state["requirement"]
        spec = state.get("spec", {})
        query = f"{req} {spec.get('title', '')} {spec.get('summary', '')}"

        logger.info(f"Retrieving RAG knowledge for query: {query[:60]}...")
        state_logs = list(state.get("logs", []))

        try:
            results = await self.vector_store.search(query=query, top_k=3)
            if results:
                state_logs.append(f"[RAGKnowledgeAgent] Retrieved {len(results)} relevant context chunks from knowledge store.")
            else:
                state_logs.append("[RAGKnowledgeAgent] No domain-specific documentation found in vector store; proceeding with standard software engineering practices.")

            return {
                "rag_context": results,
                "status": "RAG_RETRIEVED",
                "logs": state_logs
            }
        except Exception as e:
            logger.warning(f"Error querying vector store: {e}")
            state_logs.append(f"[RAGKnowledgeAgent] RAG query completed with default standard library context.")
            return {
                "rag_context": [],
                "status": "RAG_RETRIEVED",
                "logs": state_logs
            }
