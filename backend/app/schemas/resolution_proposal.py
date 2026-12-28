
from typing import Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    model_validator,
)

from backend.app.schemas.ticket import TicketUpdate


class ResolutionProposalResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    should_propose: bool
    action_type: Literal["update_ticket"] | None
    description: str
    input_data: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_proposal(self):
        if not self.should_propose:
            if self.action_type is not None:
                raise ValueError(
                    "Action type must be null when no proposal is recommended."
                )

            if self.description or self.input_data:
                raise ValueError(
                    "Description and input data must be empty when no proposal is recommended."
                )

            return self

        if self.action_type != "update_ticket":
            raise ValueError(
                "Only update_ticket proposals are supported."
            )

        if not self.description.strip():
            raise ValueError("Proposal description cannot be empty.")

        allowed_fields = {
            "subject",
            "description",
            "status",
            "priority",
            "category",
        }

        if not self.input_data:
            raise ValueError("Proposal input data cannot be empty.")

        if not set(self.input_data).issubset(allowed_fields):
            raise ValueError("Proposal contains unsupported ticket fields.")

        if any(value is None for value in self.input_data.values()):
            raise ValueError(
                "Proposal cannot contain null ticket update values."
            )

        try:
            validated_update = TicketUpdate.model_validate(
                self.input_data
            )
        except ValidationError as exc:
            raise ValueError(
                "Proposal contains invalid ticket update values."
            ) from exc

        self.input_data = validated_update.model_dump(
            exclude_unset=True
        )

        if not self.input_data:
            raise ValueError("Proposal must contain a valid ticket update.")

        return self
