
import pytest

from backend.app.llm.prompt_builder import PromptBuilder, SYSTEM_PROMPT
from backend.app.retrieval.search_service import SearchResult


@pytest.fixture
def retrieved_chunk():
    return SearchResult(
        document_id=1,
        document_title="Customer Password Reset Guide",
        category="account",
        chunk_index=0,
        content=(
            "Open the login page and click Forgot Password. "
            "Enter your registered email address."
        ),
        score=0.85,
    )


def test_build_prompt_includes_customer_question(retrieved_chunk):
    prompt = PromptBuilder.build_prompt(
        question="How can I reset my password?",
        retrieved_chunks=[retrieved_chunk],
    )

    assert "How can I reset my password?" in prompt


def test_build_prompt_includes_retrieved_content(retrieved_chunk):
    prompt = PromptBuilder.build_prompt(
        question="How can I reset my password?",
        retrieved_chunks=[retrieved_chunk],
    )

    assert "click Forgot Password" in prompt
    assert "registered email address" in prompt


def test_build_prompt_includes_source_metadata(retrieved_chunk):
    prompt = PromptBuilder.build_prompt(
        question="How can I reset my password?",
        retrieved_chunks=[retrieved_chunk],
    )

    assert "Document ID: 1" in prompt
    assert "Customer Password Reset Guide" in prompt
    assert "Category: account" in prompt


def test_build_prompt_handles_empty_retrieved_chunks():
    prompt = PromptBuilder.build_prompt(
        question="How can I reset my password?",
        retrieved_chunks=[],
    )

    assert "No relevant knowledge documents were retrieved." in prompt
    assert "verified information is unavailable" in prompt


def test_build_prompt_rejects_empty_question():
    with pytest.raises(
        ValueError,
        match="Customer question cannot be empty",
    ):
        PromptBuilder.build_prompt(
            question="   ",
            retrieved_chunks=[],
        )


def test_system_prompt_contains_grounding_instructions():
    assert "Never invent policies" in SYSTEM_PROMPT
    assert "retrieved knowledge context" in SYSTEM_PROMPT
    assert "conflicting information" in SYSTEM_PROMPT
    assert "Do not use general knowledge" in SYSTEM_PROMPT
    assert "Do not introduce additional steps" in SYSTEM_PROMPT
    assert "enough verified information" in SYSTEM_PROMPT
    assert "Do not invent document titles" in SYSTEM_PROMPT

def test_build_prompt_does_not_request_sources_section(
    retrieved_chunk,
):
    prompt = PromptBuilder.build_prompt(
        question="How can I reset my password?",
        retrieved_chunks=[retrieved_chunk],
    )

    assert "Do not generate a Sources section." in prompt
    assert "Source metadata will be provided separately" in prompt
