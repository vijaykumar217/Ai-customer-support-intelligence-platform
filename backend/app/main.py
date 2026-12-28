
from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI

from backend.app.api.routes import router
from backend.app.api.customer_routes import router as customer_router
from backend.app.api.ticket_routes import router as ticket_router
from backend.app.api.conversation_routes import (
    router as conversation_router,
)
from backend.app.api.message_routes import (
    router as message_router,
)
from backend.app.api.knowledge_document_routes import (
    router as knowledge_document_router,
)
from backend.app.api.retrieval_routes import (
    router as retrieval_router,
)
from backend.app.api.resolution_routes import (
    router as resolution_router,
)
from backend.app.api.approval_routes import (
    router as approval_router,
)
from backend.app.api.workflow_routes import (
    router as workflow_router,
)

from backend.app.config.settings import get_settings
from backend.app.monitoring.logging_config import setup_logging

from backend.app.retrieval.embedding_service import EmbeddingService
from backend.app.retrieval.vector_store import VectorStore
from backend.app.retrieval.search_service import SearchService
from backend.app.retrieval.retrieval_service import RetrievalService

from backend.app.llm.groq_client import GroqClient
from backend.app.llm.answer_generation_service import (
    AnswerGenerationService,
)
from backend.app.llm.resolution_proposal_service import (
    ResolutionProposalService,
)
from backend.app.agents.tool_calling_service import ToolCallingService
from backend.app.agents.customer_support_agent import CustomerSupportAgent
from backend.app.workflows.resolution_workflow import ResolutionWorkflow
from backend.app.api.auth_routes import router as auth_router
from backend.app.api.agent_routes import router as agent_router

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging(settings.log_level)

    logger = logging.getLogger("platform.startup")

    embedding_service = EmbeddingService()

    vector_store = VectorStore(
        storage_path=settings.qdrant_storage_path,
        embedding_dimension=embedding_service.embedding_dimension,
    )

    app.state.embedding_service = embedding_service
    app.state.vector_store = vector_store

    search_service = SearchService(
        embedding_service=embedding_service,
        vector_store=vector_store,
    )

    retrieval_service = RetrievalService(
        search_service=search_service,
    )

    groq_client = GroqClient()

    answer_generation_service = AnswerGenerationService(
        retrieval_service=retrieval_service,
        groq_client=groq_client,
    )

    resolution_proposal_service = ResolutionProposalService(
        groq_client=groq_client,
    )

    resolution_workflow = ResolutionWorkflow(
        resolution_proposal_service=resolution_proposal_service,
    )

    tool_calling_service = ToolCallingService(
        groq_client=groq_client,
        retrieval_service=retrieval_service,
        resolution_workflow=resolution_workflow,
    )

    customer_support_agent = CustomerSupportAgent(
        answer_generation_service=answer_generation_service,
        resolution_workflow=resolution_workflow,
        tool_calling_service=tool_calling_service,
    )

    app.state.retrieval_service = retrieval_service
    app.state.groq_client = groq_client
    app.state.answer_generation_service = answer_generation_service
    app.state.customer_support_agent = customer_support_agent
    app.state.resolution_proposal_service = resolution_proposal_service
    app.state.resolution_workflow = resolution_workflow
    app.state.tool_calling_service = tool_calling_service

    logger.info("Application startup completed")

    try:
        yield
    finally:
        vector_store.close()
        logger.info("Application shutdown completed")


app = FastAPI(
    title=settings.app_name,
    debug=settings.debug,
    lifespan=lifespan,
)


app.include_router(router, prefix=settings.api_v1_prefix)
app.include_router(customer_router, prefix=settings.api_v1_prefix)
app.include_router(ticket_router, prefix=settings.api_v1_prefix)
app.include_router(conversation_router, prefix=settings.api_v1_prefix)
app.include_router(message_router, prefix=settings.api_v1_prefix)

app.include_router(
    knowledge_document_router,
    prefix=settings.api_v1_prefix,
)

app.include_router(
    retrieval_router,
    prefix=settings.api_v1_prefix,
)

app.include_router(
    resolution_router,
    prefix=settings.api_v1_prefix,
)

app.include_router(
    approval_router,
    prefix=settings.api_v1_prefix,
)

app.include_router(
    workflow_router,
    prefix=settings.api_v1_prefix,
)

app.include_router(
    auth_router,
    prefix=settings.api_v1_prefix,
)

app.include_router(
    agent_router,
    prefix=settings.api_v1_prefix,
)
