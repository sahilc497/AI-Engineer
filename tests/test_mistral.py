import pytest
from app.llm.mistral_provider import MistralProvider

@pytest.mark.asyncio
async def test_mistral_chat_and_embeddings():
    provider = MistralProvider()
    
    # 1. Test chat completion
    res = await provider.generate(
        prompt="Reply with exactly the word 'PONG' and nothing else.",
        system_prompt="You are a ping-pong bot."
    )
    print(f"\nMistral Chat Response: {res.strip()}")
    assert len(res) > 0

    # 2. Test embeddings
    embs = await provider.generate_embeddings(["Autonomous Multi-Agent AI System"])
    assert len(embs) == 1
    assert len(embs[0]) > 0
    print(f"Mistral Embedding Dimension: {len(embs[0])}")
