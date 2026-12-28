
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request,
    status,
)
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.api.auth_dependencies import get_current_user
from backend.app.api.authorization import ensure_conversation_access
from backend.app.database.session import get_db
from backend.app.models.user import User


router = APIRouter(
    prefix="/agent",
    tags=["AI Customer Support Agent"],
)


class AgentMessageRequest(BaseModel):
    conversation_id: int = Field(gt=0)
    content: str = Field(min_length=1)


@router.post(
    "/messages",
    status_code=status.HTTP_200_OK,
)
async def process_agent_message(
    message_data: AgentMessageRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ensure_conversation_access(
        db,
        current_user,
        message_data.conversation_id,
    )

    agent = request.app.state.customer_support_agent

    try:
        result = await agent.process_message(
            db=db,
            conversation_id=message_data.conversation_id,
            content=message_data.content,
        )
        return result

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
