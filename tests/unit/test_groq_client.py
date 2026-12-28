
import pytest
import httpx
from unittest.mock import AsyncMock, MagicMock, patch

from backend.app.llm.groq_client import GroqClient


@pytest.fixture
def groq_client():
    with patch(
        "backend.app.llm.groq_client.get_settings"
    ) as mock_settings:
        mock_settings.return_value.groq_api_key = "test-api-key"

        return GroqClient()


def test_groq_client_initializes_with_api_key(groq_client):
    assert groq_client.api_key == "test-api-key"
    assert groq_client.model == "openai/gpt-oss-20b"


def test_groq_client_rejects_missing_api_key():
    with patch(
        "backend.app.llm.groq_client.get_settings"
    ) as mock_settings:
        mock_settings.return_value.groq_api_key = None

        with pytest.raises(
            ValueError,
            match="GROQ_API_KEY is not configured",
        ):
            GroqClient()



@pytest.mark.asyncio
async def test_generate_returns_response(groq_client):
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "choices": [
            {
                "message": {
                    "content": "You can reset your password from the login page."
                }
            }
        ]
    }

    with patch(
        "backend.app.llm.groq_client.httpx.AsyncClient"
    ) as mock_client_class:
        mock_client = AsyncMock()
        mock_client.post.return_value = mock_response

        mock_client_class.return_value.__aenter__.return_value = mock_client

        result = await groq_client.generate(
            prompt="How can I reset my password?"
        )

    assert result == "You can reset your password from the login page."



@pytest.mark.asyncio
async def test_generate_rejects_empty_prompt(groq_client):
    with pytest.raises(ValueError, match="Prompt cannot be empty"):
        await groq_client.generate("   ")


@pytest.mark.asyncio
async def test_generate_handles_timeout(groq_client):
    with patch(
        "backend.app.llm.groq_client.httpx.AsyncClient"
    ) as mock_client_class:
        mock_client = AsyncMock()

        mock_client.post.side_effect = httpx.TimeoutException(
            "Request timed out"
        )

        mock_client_class.return_value.__aenter__.return_value = mock_client

        with pytest.raises(
            RuntimeError,
            match="Groq API request timed out",
        ):
            await groq_client.generate(
                prompt="How can I reset my password?"
            )


@pytest.mark.asyncio
async def test_generate_handles_network_error(groq_client):
    with patch(
        "backend.app.llm.groq_client.httpx.AsyncClient"
    ) as mock_client_class:
        mock_client = AsyncMock()

        mock_client.post.side_effect = httpx.ConnectError(
            "Connection failed"
        )

        mock_client_class.return_value.__aenter__.return_value = mock_client

        with pytest.raises(
            RuntimeError,
            match="Unable to connect to Groq API",
        ):
            await groq_client.generate(
                prompt="How can I reset my password?"
            )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "status_code",
    [401, 429, 500],
)
async def test_generate_handles_http_errors(groq_client, status_code):
    mock_response = MagicMock()
    mock_response.status_code = status_code

    mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
        f"HTTP {status_code}",
        request=httpx.Request(
            "POST",
            GroqClient.BASE_URL,
        ),
        response=httpx.Response(status_code=status_code),
    )

    with patch(
        "backend.app.llm.groq_client.httpx.AsyncClient"
    ) as mock_client_class:
        mock_client = AsyncMock()
        mock_client.post.return_value = mock_response

        mock_client_class.return_value.__aenter__.return_value = mock_client

        with pytest.raises(
            RuntimeError,
            match=f"Groq API returned HTTP {status_code}",
        ):
            await groq_client.generate(
                prompt="How can I reset my password?"
            )


@pytest.mark.asyncio
async def test_generate_handles_invalid_response(groq_client):
    mock_response = MagicMock()
    mock_response.json.return_value = {
        "unexpected": "response"
    }

    with patch(
        "backend.app.llm.groq_client.httpx.AsyncClient"
    ) as mock_client_class:
        mock_client = AsyncMock()
        mock_client.post.return_value = mock_response

        mock_client_class.return_value.__aenter__.return_value = mock_client

        with pytest.raises(
            RuntimeError,
            match="Groq API returned an invalid response",
        ):
            await groq_client.generate(
                prompt="How can I reset my password?"
            )


def test_groq_client_rejects_empty_model_name():
    with patch(
        "backend.app.llm.groq_client.get_settings"
    ) as mock_settings:
        mock_settings.return_value.groq_api_key = "test-api-key"

        with pytest.raises(
            ValueError,
            match="Model name cannot be empty",
        ):
            GroqClient(model="   ")


def test_groq_client_rejects_zero_timeout():
    with patch(
        "backend.app.llm.groq_client.get_settings"
    ) as mock_settings:
        mock_settings.return_value.groq_api_key = "test-api-key"

        with pytest.raises(
            ValueError,
            match="Timeout must be greater than zero",
        ):
            GroqClient(timeout=0)


def test_groq_client_rejects_negative_timeout():
    with patch(
        "backend.app.llm.groq_client.get_settings"
    ) as mock_settings:
        mock_settings.return_value.groq_api_key = "test-api-key"

        with pytest.raises(
            ValueError,
            match="Timeout must be greater than zero",
        ):
            GroqClient(timeout=-5)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "temperature",
    [-0.1, 2.1],
)
async def test_generate_rejects_invalid_temperature(
    groq_client,
    temperature,
):
    with pytest.raises(
        ValueError,
        match="Temperature must be between 0.0 and 2.0",
    ):
        await groq_client.generate(
            prompt="How can I reset my password?",
            temperature=temperature,
        )


@pytest.mark.asyncio
async def test_generate_rejects_zero_max_tokens(groq_client):
    with pytest.raises(
        ValueError,
        match="max_tokens must be greater than zero",
    ):
        await groq_client.generate(
            prompt="How can I reset my password?",
            max_tokens=0,
        )


@pytest.mark.asyncio
async def test_generate_rejects_negative_max_tokens(groq_client):
    with pytest.raises(
        ValueError,
        match="max_tokens must be greater than zero",
    ):
        await groq_client.generate(
            prompt="How can I reset my password?",
            max_tokens=-10,
        )

@pytest.mark.asyncio
async def test_generate_with_tools_returns_tool_call(groq_client):
    tool_call = {
        "id": "call_123",
        "type": "function",
        "function": {
            "name": "search_knowledge_base",
            "arguments": '{"query": "password reset"}',
        },
    }

    mock_response = MagicMock()
    mock_response.json.return_value = {
        "choices": [
            {
                "message": {
                    "role": "assistant",
                    "content": None,
                    "tool_calls": [tool_call],
                }
            }
        ]
    }

    tools = [
        {
            "type": "function",
            "function": {
                "name": "search_knowledge_base",
                "description": "Search support documentation.",
                "parameters": {
                    "type": "object",
                    "properties": {},
                },
            },
        }
    ]

    with patch(
        "backend.app.llm.groq_client.httpx.AsyncClient"
    ) as mock_client_class:
        mock_client = AsyncMock()
        mock_client.post.return_value = mock_response
        mock_client_class.return_value.__aenter__.return_value = mock_client

        result = await groq_client.generate_with_tools(
            messages=[
                {"role": "user", "content": "How do I reset my password?"}
            ],
            tools=tools,
        )

    assert result["tool_calls"] == [tool_call]

    payload = mock_client.post.call_args.kwargs["json"]
    assert payload["tools"] == tools
    assert payload["tool_choice"] == "auto"
