
from evaluation.run_agent_evaluation import (
    build_report,
    evaluate_case,
)


class FakeTicket:
    subject = "Evaluation ticket AGENT-002"
    status = "open"
    priority = "medium"


def test_tool_selection_requires_exact_tool_set():
    case = {
        "id": "AGENT-002",
        "category": "ticket_information",
        "expected_tools": ["get_ticket_details"],
        "expected_behavior": "ticket_details_answer",
    }

    response = {
        "tools_used": [
            "get_ticket_details",
            "search_knowledge_base",
        ],
        "answer": "The ticket is currently open.",
        "has_context": False,
        "sources": [],
    }

    result = evaluate_case(case, response, FakeTicket())

    assert result["tools_passed"] is False
    assert result["passed"] is False


def test_ticket_details_behavior():
    case = {
        "id": "AGENT-002",
        "category": "ticket_information",
        "expected_tools": ["get_ticket_details"],
        "expected_behavior": "ticket_details_answer",
    }

    response = {
        "tools_used": ["get_ticket_details"],
        "answer": "Your ticket is currently open.",
        "has_context": False,
        "sources": [],
    }

    result = evaluate_case(case, response, FakeTicket())

    assert result["tools_passed"] is True
    assert result["behavior_passed"] is True
    assert result["passed"] is True


def test_approval_behavior_requires_pending_approval():
    case = {
        "id": "AGENT-003",
        "category": "resolution_workflow",
        "expected_tools": ["propose_ticket_update"],
        "expected_behavior": "approval_required",
    }

    response = {
        "tools_used": ["propose_ticket_update"],
        "answer": "Your request is awaiting approval.",
        "has_context": False,
        "sources": [],
        "resolution_action": {"id": 1},
        "approval_request": {"id": 1, "status": "pending"},
    }

    result = evaluate_case(case, response, FakeTicket())

    assert result["passed"] is True


def test_report_metrics():
    results = [
        {
            "case_id": "AGENT-001",
            "passed": True,
            "tools_passed": True,
            "behavior_passed": True,
        },
        {
            "case_id": "AGENT-002",
            "passed": False,
            "tools_passed": True,
            "behavior_passed": False,
        },
    ]

    report = build_report(results, "test-run")

    assert report["total_cases"] == 2
    assert report["passed"] == 1
    assert report["failed"] == 1
    assert report["pass_rate_percent"] == 50.0
    assert report["tool_selection_accuracy_percent"] == 100.0
    assert report["behavior_accuracy_percent"] == 50.0
