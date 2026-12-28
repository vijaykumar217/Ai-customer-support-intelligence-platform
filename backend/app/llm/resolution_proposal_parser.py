
import json
from typing import Any

from pydantic import ValidationError

from backend.app.schemas.resolution_proposal import (
    ResolutionProposalResponse,
)


def parse_resolution_proposal(
    raw_response: str,
) -> ResolutionProposalResponse:

    if not raw_response or not raw_response.strip():
        raise ValueError("AI resolution response cannot be empty.")

    try:
        response_data: dict[str, Any] = json.loads(raw_response)
    except json.JSONDecodeError as exc:
        raise ValueError(
            "AI resolution response is not valid JSON."
        ) from exc

    if not isinstance(response_data, dict):
        raise ValueError("AI resolution response must be a JSON object.")

    try:
        return ResolutionProposalResponse.model_validate(response_data)
    except ValidationError as exc:
        raise ValueError(
            "AI resolution response failed validation."
        ) from exc
