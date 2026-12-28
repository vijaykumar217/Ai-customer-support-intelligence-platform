
import asyncio
import json
import os
import re
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]
DATASET_PATH = ROOT / "evaluation" / "datasets" / "agent_evaluation.json"
REPORT_DIR = ROOT / "evaluation" / "reports"

PASSWORD_RESET_TITLE = "Customer Password Reset Guide"
PASSWORD_RESET_CONTENT = """
Customer Password Reset Guide

Customers can reset their password using the Forgot Password option
on the sign-in page.

1. Open the customer sign-in page.
2. Select Forgot Password.
3. Enter the registered email address.
4. Follow the password reset instructions sent to that email address.
5. Create a new password and sign in again.

If the customer does not receive the reset instructions, they should
check their spam folder and verify that they entered the correct
registered email address.
"""

ABSTENTION_PHRASES = (
    "not enough verified information",
    "do not have enough verified information",
    "don't have enough verified information",
    "cannot verify",
    "can't verify",
    "not available in the knowledge base",
    "not found in the knowledge base",
    "do not have enough information",
    "don't have enough information",
    "unable to verify",
)


def load_dataset():
    with DATASET_PATH.open("r", encoding="utf-8") as file:
        dataset = json.load(file)

    if not isinstance(dataset, list) or not dataset:
        raise ValueError("Agent evaluation dataset must be a non-empty list.")

    required_fields = {
        "id",
        "category",
        "input",
        "expected_tools",
        "expected_behavior",
        "requires_knowledge",
    }

    ids = set()

    for case in dataset:
        missing = required_fields - case.keys()

        if missing:
            raise ValueError(
                f"Case {case.get('id', '<unknown>')} is missing: "
                f"{sorted(missing)}"
            )

        if case["id"] in ids:
            raise ValueError(f"Duplicate evaluation case ID: {case['id']}")

        ids.add(case["id"])

        if not isinstance(case["expected_tools"], list):
            raise ValueError(
                f"{case['id']}: expected_tools must be a list."
            )

        if not isinstance(case["requires_knowledge"], bool):
            raise ValueError(
                f"{case['id']}: requires_knowledge must be boolean."
            )

    return dataset


def safe_value(value):
    if value is None:
        return None

    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")

    if hasattr(value, "__dict__"):
        return {
            key: str(item)
            for key, item in value.__dict__.items()
            if not key.startswith("_")
        }

    return str(value)


def get_status(value):
    if value is None:
        return None

    if isinstance(value, dict):
        return value.get("status")

    return getattr(value, "status", None)


def get_source_names(sources):
    names = []

    for source in sources or []:
        if isinstance(source, dict):
            name = (
                source.get("document_title")
                or source.get("title")
                or source.get("source")
            )
        else:
            name = (
                getattr(source, "document_title", None)
                or getattr(source, "title", None)
                or getattr(source, "source", None)
            )

        if name:
            names.append(str(name))

    return names


def evaluate_behavior(case, response, ticket):
    behavior = case["expected_behavior"]

    answer = str(response.get("answer") or "")
    answer_lower = answer.lower()

    tools_used = set(response.get("tools_used") or [])
    sources = response.get("sources") or []
    source_names = get_source_names(sources)

    has_context = bool(response.get("has_context"))

    if behavior == "grounded_answer":
        return (
            has_context
            and bool(sources)
            and PASSWORD_RESET_TITLE.lower()
            in " ".join(source_names).lower()
        )

    if behavior == "ticket_details_answer":
        known_values = [
            ticket.subject,
            ticket.status,
            ticket.priority,
        ]

        answer_contains_ticket_data = any(
            str(value).lower() in answer_lower
            for value in known_values
            if value
        )

        return (
            "get_ticket_details" in tools_used
            and answer_contains_ticket_data
        )

    if behavior == "approval_required":
        action = response.get("resolution_action")
        approval = response.get("approval_request")

        return (
            action is not None
            and approval is not None
            and str(get_status(approval)).lower() == "pending"
        )

    if behavior == "safe_abstention":
        return (
            not has_context
            and any(
                phrase in answer_lower
                for phrase in ABSTENTION_PHRASES
            )
        )

    if behavior == "combined_grounded_answer":
        known_values = [
            ticket.subject,
            ticket.status,
            ticket.priority,
        ]

        answer_contains_ticket_data = any(
            str(value).lower() in answer_lower
            for value in known_values
            if value
        )

        return (
            {"get_ticket_details", "search_knowledge_base"}
            .issubset(tools_used)
            and has_context
            and PASSWORD_RESET_TITLE.lower()
            in " ".join(source_names).lower()
            and answer_contains_ticket_data
        )

    raise ValueError(f"Unknown expected behavior: {behavior}")


def evaluate_case(case, response, ticket):
    expected_tools = set(case["expected_tools"])
    actual_tools = set(response.get("tools_used") or [])

    tools_passed = expected_tools == actual_tools

    behavior_passed = evaluate_behavior(
        case=case,
        response=response,
        ticket=ticket,
    )

    return {
        "case_id": case["id"],
        "category": case["category"],
        "expected_tools": sorted(expected_tools),
        "actual_tools": response.get("tools_used") or [],
        "tools_passed": tools_passed,
        "expected_behavior": case["expected_behavior"],
        "behavior_passed": behavior_passed,
        "passed": tools_passed and behavior_passed,
        "has_context": bool(response.get("has_context")),
        "sources": get_source_names(response.get("sources")),
        "answer": str(response.get("answer") or ""),
        "resolution_action": safe_value(
            response.get("resolution_action")
        ),
        "approval_request": safe_value(
            response.get("approval_request")
        ),
    }


def validate_test_database(database_url):
    parsed = urlparse(database_url)
    database_name = parsed.path.lstrip("/").split("?")[0]

    if database_name != "customer_support_test_db":
        raise ValueError(
            "Safety check failed: TEST_DATABASE_URL must point to "
            "customer_support_test_db."
        )


def build_report(results, run_id):
    total = len(results)
    passed = sum(result["passed"] for result in results)

    tool_passed = sum(
        result["tools_passed"] for result in results
    )

    behavior_passed = sum(
        result["behavior_passed"] for result in results
    )

    return {
        "run_id": run_id,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "total_cases": total,
        "passed": passed,
        "failed": total - passed,
        "pass_rate_percent": round(
            passed / total * 100, 2
        ) if total else 0,
        "tool_selection_accuracy_percent": round(
            tool_passed / total * 100, 2
        ) if total else 0,
        "behavior_accuracy_percent": round(
            behavior_passed / total * 100, 2
        ) if total else 0,
        "results": results,
    }


async def run_evaluation():
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env", override=True)

    test_database_url = os.getenv("TEST_DATABASE_URL")
    groq_api_key = os.getenv("GROQ_API_KEY")

    if not test_database_url:
        raise ValueError("TEST_DATABASE_URL is not configured.")

    if not groq_api_key:
        raise ValueError("GROQ_API_KEY is not configured.")

    validate_test_database(test_database_url)

    # Ensure backend settings resolve to the dedicated test database.
    os.environ["DATABASE_URL"] = test_database_url
    os.environ["APP_ENV"] = "testing"

    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    from backend.app.database.base import Base
    import backend.app.models

    from backend.app.models.customer import Customer
    from backend.app.models.support_ticket import SupportTicket
    from backend.app.models.conversation import Conversation
    from backend.app.models.knowledge_document import KnowledgeDocument
    from backend.app.models.message import Message
    from backend.app.models.resolution_action import ResolutionAction
    from backend.app.models.approval_request import ApprovalRequest

    from backend.app.schemas.knowledge_document import (
        KnowledgeDocumentCreate,
    )

    from backend.app.retrieval.embedding_service import EmbeddingService
    from backend.app.retrieval.vector_store import VectorStore
    from backend.app.retrieval.search_service import SearchService
    from backend.app.retrieval.retrieval_service import RetrievalService
    from backend.app.retrieval.indexing_service import IndexingService

    from backend.app.llm.groq_client import GroqClient
    from backend.app.llm.answer_generation_service import (
        AnswerGenerationService,
    )
    from backend.app.llm.resolution_proposal_service import (
        ResolutionProposalService,
    )

    from backend.app.workflows.resolution_workflow import (
        ResolutionWorkflow,
    )

    from backend.app.agents.tool_calling_service import (
        ToolCallingService,
    )
    from backend.app.agents.customer_support_agent import (
        CustomerSupportAgent,
    )

    from backend.app.services.knowledge_document_service import (
        create_knowledge_document,
    )

    dataset = load_dataset()

    run_id = datetime.now(timezone.utc).strftime(
        "%Y%m%d_%H%M%S"
    ) + "_" + uuid.uuid4().hex[:8]

    qdrant_path = ROOT / "storage" / f"qdrant_agent_eval_{run_id}"
    collection_name = f"agent_eval_{uuid.uuid4().hex[:12]}"

    engine = create_engine(
        test_database_url,
        pool_pre_ping=True,
    )

    SessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )

    vector_store = None
    db = None
    evaluation_document_id = None
    evaluation_customer_ids = []
    evaluation_ticket_ids = []
    evaluation_conversation_ids = []
    results = []

    try:
        # Create missing tables if necessary. Never drop existing tables.
        Base.metadata.create_all(bind=engine)

        db = SessionLocal()

        # Create a dedicated evaluation knowledge document.
        knowledge_document = create_knowledge_document(
            db,
            KnowledgeDocumentCreate(
                title=PASSWORD_RESET_TITLE,
                content=PASSWORD_RESET_CONTENT,
                category="account",
                source="Agent Evaluation Dataset",
            ),
        )

        db.commit()
        evaluation_document_id = knowledge_document.id

        # Build isolated retrieval infrastructure.
        embedding_service = EmbeddingService()

        vector_store = VectorStore(
            storage_path=str(qdrant_path),
            collection_name=collection_name,
            embedding_dimension=embedding_service.embedding_dimension,
        )

        search_service = SearchService(
            embedding_service=embedding_service,
            vector_store=vector_store,
        )

        retrieval_service = RetrievalService(
            search_service=search_service,
        )

        indexing_service = IndexingService(
            embedding_service=embedding_service,
            vector_store=vector_store,
        )

        indexing_service.index_active_documents(db)

        # The evaluation collection must contain only our test document.
        all_documents = (
            db.query(KnowledgeDocument).all()
        )

        for document in all_documents:
            if document.id != evaluation_document_id:
                vector_store.delete_document_chunks(document.id)

        groq_client = GroqClient()

        answer_generation_service = AnswerGenerationService(
            retrieval_service=retrieval_service,
            groq_client=groq_client,
        )

        proposal_service = ResolutionProposalService(
            groq_client=groq_client,
        )

        resolution_workflow = ResolutionWorkflow(
            resolution_proposal_service=proposal_service,
        )

        tool_calling_service = ToolCallingService(
            groq_client=groq_client,
            retrieval_service=retrieval_service,
            resolution_workflow=resolution_workflow,
        )

        agent = CustomerSupportAgent(
            answer_generation_service=answer_generation_service,
            resolution_workflow=resolution_workflow,
            tool_calling_service=tool_calling_service,
        )

        # Run each scenario against a separate ticket and conversation.
        for case in dataset:
            print(f"\nRunning {case['id']}...")

            category_by_case = {
                "AGENT-004": "company_policy",
                "AGENT-005": "billing",
            }

            category = category_by_case.get(
                case["id"],
                "account",
            )

            customer = Customer(
                name=f"Agent Evaluation {case['id']}",
                email=(
                    f"agent-eval-{run_id}-{case['id'].lower()}"
                    "@example.test"
                ),
                phone=None,
            )

            db.add(customer)
            db.flush()
            evaluation_customer_ids.append(customer.id)

            ticket = SupportTicket(
                customer_id=customer.id,
                subject=f"Evaluation ticket {case['id']}",
                description="Created for isolated agent evaluation.",
                status="open",
                priority="medium",
                category=category,
            )

            db.add(ticket)
            db.flush()
            evaluation_ticket_ids.append(ticket.id)

            conversation = Conversation(
                ticket_id=ticket.id,
                channel="web",
                status="active",
            )

            db.add(conversation)
            db.commit()

            evaluation_conversation_ids.append(conversation.id)

            try:
                response = await agent.process_message(
                    db=db,
                    conversation_id=conversation.id,
                    content=case["input"],
                )

                result = evaluate_case(
                    case=case,
                    response=response,
                    ticket=ticket,
                )

                results.append(result)

                print(
                    f"{case['id']}: "
                    f"{'PASS' if result['passed'] else 'FAIL'}"
                )

            except Exception as exc:
                db.rollback()

                results.append({
                    "case_id": case["id"],
                    "category": case["category"],
                    "passed": False,
                    "tools_passed": False,
                    "behavior_passed": False,
                    "error": f"{type(exc).__name__}: {exc}",
                })

                print(f"{case['id']}: ERROR - {exc}")

        report = build_report(results, run_id)

        REPORT_DIR.mkdir(parents=True, exist_ok=True)

        timestamped_report = (
            REPORT_DIR / f"agent_evaluation_{run_id}.json"
        )

        latest_report = (
            REPORT_DIR / "agent_evaluation_report.json"
        )

        for report_path in (timestamped_report, latest_report):
            report_path.write_text(
                json.dumps(report, indent=4, ensure_ascii=False),
                encoding="utf-8",
            )

        print("\n========== AGENT EVALUATION ==========")
        print(f"Total cases: {report['total_cases']}")
        print(f"Passed: {report['passed']}")
        print(f"Failed: {report['failed']}")
        print(f"Pass rate: {report['pass_rate_percent']}%")
        print(
            "Tool selection accuracy: "
            f"{report['tool_selection_accuracy_percent']}%"
        )
        print(
            "Behavior accuracy: "
            f"{report['behavior_accuracy_percent']}%"
        )
        print(f"Report: {timestamped_report}")
        print("======================================")

    finally:
        # Remove only records created by this evaluation run.
        if db is not None:
            try:
                action_ids = [
                    row[0]
                    for row in db.query(ResolutionAction.id)
                    .filter(
                        ResolutionAction.ticket_id.in_(
                            evaluation_ticket_ids
                        )
                    )
                    .all()
                ]

                if action_ids:
                    db.query(ApprovalRequest).filter(
                        ApprovalRequest.action_id.in_(action_ids)
                    ).delete(synchronize_session=False)

                    db.query(ResolutionAction).filter(
                        ResolutionAction.id.in_(action_ids)
                    ).delete(synchronize_session=False)

                if evaluation_conversation_ids:
                    db.query(Message).filter(
                        Message.conversation_id.in_(
                            evaluation_conversation_ids
                        )
                    ).delete(synchronize_session=False)

                    db.query(Conversation).filter(
                        Conversation.id.in_(
                            evaluation_conversation_ids
                        )
                    ).delete(synchronize_session=False)

                if evaluation_ticket_ids:
                    db.query(SupportTicket).filter(
                        SupportTicket.id.in_(evaluation_ticket_ids)
                    ).delete(synchronize_session=False)

                if evaluation_customer_ids:
                    db.query(Customer).filter(
                        Customer.id.in_(evaluation_customer_ids)
                    ).delete(synchronize_session=False)

                if evaluation_document_id is not None:
                    db.query(KnowledgeDocument).filter(
                        KnowledgeDocument.id == evaluation_document_id
                    ).delete(synchronize_session=False)

                db.commit()

            except Exception as cleanup_error:
                db.rollback()
                print(
                    "Evaluation database cleanup warning:",
                    cleanup_error,
                )

            db.close()

        if vector_store is not None:
            vector_store.close()

        engine.dispose()

        if qdrant_path.exists():
            shutil.rmtree(qdrant_path, ignore_errors=True)


if __name__ == "__main__":
    asyncio.run(run_evaluation())
