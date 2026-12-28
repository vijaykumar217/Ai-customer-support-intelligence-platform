
import asyncio
import time

import httpx

from backend.app.config.settings import get_settings


class GroqClient:
    BASE_URL = "https://api.groq.com/openai/v1/chat/completions"
    RATE_LIMIT_INTERVAL = 7.0

    def __init__(
        self,
        model: str = "openai/gpt-oss-20b",
        timeout: float = 30.0,
    ):
        settings = get_settings()

        if not settings.groq_api_key:
            raise ValueError("GROQ_API_KEY is not configured.")

        if not model or not model.strip():
            raise ValueError("Model name cannot be empty.")

        if timeout <= 0:
            raise ValueError("Timeout must be greater than zero.")

        self.api_key = settings.groq_api_key
        self.model = model
        self.timeout = timeout

        # Rate-limit state shared by calls using this client instance.
        self._rate_limit_lock = asyncio.Lock()
        self._next_request_time = 0.0

    async def _wait_for_rate_limit(self) -> None:
        """Space request starts to remain below the configured RPM limit."""

        async with self._rate_limit_lock:
            now = time.monotonic()
            wait_time = max(0.0, self._next_request_time - now)

            self._next_request_time = (
                max(now, self._next_request_time)
                + self.RATE_LIMIT_INTERVAL
            )

        if wait_time > 0:
            await asyncio.sleep(wait_time)

    async def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.2,
        max_tokens: int = 1024,
    ) -> str:
        if not prompt or not prompt.strip():
            raise ValueError("Prompt cannot be empty.")

        if not 0.0 <= temperature <= 2.0:
            raise ValueError("Temperature must be between 0.0 and 2.0.")

        if max_tokens < 1:
            raise ValueError("max_tokens must be greater than zero.")

        messages = []

        if system_prompt:
            messages.append({
                "role": "system",
                "content": system_prompt,
            })

        messages.append({
            "role": "user",
            "content": prompt,
        })

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_completion_tokens": max_tokens,
        }

        try:
            await self._wait_for_rate_limit()

            async with httpx.AsyncClient(
                timeout=self.timeout
            ) as client:
                response = await client.post(
                    self.BASE_URL,
                    headers=headers,
                    json=payload,
                )

            response.raise_for_status()

            result = response.json()
            content = result["choices"][0]["message"]["content"]

            if not isinstance(content, str) or not content.strip():
                raise ValueError(
                    "Groq returned an empty or invalid response."
                )

            return content

        except httpx.TimeoutException as exc:
            raise RuntimeError(
                "Groq API request timed out."
            ) from exc

        except httpx.HTTPStatusError as exc:
            status_code = exc.response.status_code

            try:
                error_data = exc.response.json()
                error_info = error_data.get("error", {})

                if isinstance(error_info, dict):
                    error_message = error_info.get(
                        "message",
                        "No additional error details available.",
                    )
                    error_type = error_info.get("type", "unknown")
                else:
                    error_message = str(error_info)
                    error_type = "unknown"

            except (ValueError, AttributeError):
                error_message = (
                    "Unable to parse Groq error response."
                )
                error_type = "unknown"

            raise RuntimeError(
                f"Groq API returned HTTP {status_code}. "
                f"Error type: {error_type}. "
                f"Details: {error_message}"
            ) from exc

        except httpx.RequestError as exc:
            raise RuntimeError(
                "Unable to connect to Groq API."
            ) from exc

        except (KeyError, IndexError, TypeError) as exc:
            raise RuntimeError(
                "Groq API returned an invalid response."
            ) from exc

    async def generate_with_tools(
        self,
        messages: list[dict],
        tools: list[dict],
        temperature: float = 0.2,
        max_tokens: int = 1024,
    ) -> dict:
        """Generate an assistant message with optional function calls."""

        if not messages:
            raise ValueError("Messages cannot be empty.")

        if not 0.0 <= temperature <= 2.0:
            raise ValueError("Temperature must be between 0.0 and 2.0.")

        if max_tokens < 1:
            raise ValueError("max_tokens must be greater than zero.")

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_completion_tokens": max_tokens,
        }

        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        try:
            await self._wait_for_rate_limit()

            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    self.BASE_URL,
                    headers=headers,
                    json=payload,
                )

            response.raise_for_status()
            result = response.json()
            message = result["choices"][0]["message"]

            if not isinstance(message, dict):
                raise TypeError("Invalid assistant message.")

            if not isinstance(message.get("content"), (str, type(None))):
                raise TypeError("Invalid assistant message content.")

            tool_calls = message.get("tool_calls", [])

            if not isinstance(tool_calls, list):
                raise TypeError("Invalid tool calls.")

            return message

        except httpx.TimeoutException as exc:
            raise RuntimeError("Groq API request timed out.") from exc

        except httpx.HTTPStatusError as exc:
            status_code = exc.response.status_code

            try:
                error_data = exc.response.json()
                error_info = error_data.get("error", {})
                if isinstance(error_info, dict):
                    error_message = error_info.get(
                        "message",
                        "No additional error details available.",
                    )
                    error_type = error_info.get("type", "unknown")
                else:
                    error_message = str(error_info)
                    error_type = "unknown"
            except (ValueError, AttributeError):
                error_message = "Unable to parse Groq error response."
                error_type = "unknown"

            raise RuntimeError(
                f"Groq API returned HTTP {status_code}. "
                f"Error type: {error_type}. Details: {error_message}"
            ) from exc

        except httpx.RequestError as exc:
            raise RuntimeError(
                "Unable to connect to Groq API."
            ) from exc

        except (KeyError, IndexError, TypeError) as exc:
            raise RuntimeError(
                "Groq API returned an invalid response."
            ) from exc
