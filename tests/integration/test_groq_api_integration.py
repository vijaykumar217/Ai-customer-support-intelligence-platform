
import pytest

from backend.app.llm.groq_client import GroqClient


@pytest.mark.asyncio
async def test_groq_api_generates_customer_support_response():
    client = GroqClient()

    response = await client.generate(
        prompt="A customer asks: How can I reset my password? "
        "Give a short, polite response.",
        system_prompt=(
            "You are a professional customer support assistant. "
            "Provide clear and helpful answers."
        ),
        temperature=0.2,
        max_tokens=150,
    )

    assert isinstance(response, str)
    assert response.strip()

    print("\nGroq API response:")
    print(response)
