
from backend.app.llm.groq_client import GroqClient
from backend.app.llm.prompt_builder import PromptBuilder, SYSTEM_PROMPT
from backend.app.retrieval.retrieval_service import RetrievalService


class AnswerGenerationService:
    def __init__(
        self,
        retrieval_service: RetrievalService,
        groq_client: GroqClient,
    ):
        self.retrieval_service = retrieval_service
        self.groq_client = groq_client

    async def generate_answer(
        self,
        question: str,
        limit: int = 5,
        category: str | None = None,
        score_threshold: float | None = None,
    ) -> dict:
        if not question or not question.strip():
            raise ValueError("Customer question cannot be empty.")

        retrieval_response = self.retrieval_service.retrieve(
            query=question,
            limit=limit,
            category=category,
            score_threshold=score_threshold,
        )

        if not retrieval_response.has_results:
            return {
                "question": question,
                "answer": (
                    "I do not have enough verified information "
                    "to answer this question."
                ),
                "has_context": False,
                "sources": [],
                "retrieved_context": [],
            }

        prompt = PromptBuilder.build_prompt(
            question=question,
            retrieved_chunks=retrieval_response.results,
        )

        answer = await self.groq_client.generate(
            prompt=prompt,
            system_prompt=SYSTEM_PROMPT,
            temperature=0.2,
            max_tokens=1024,
        )

        sources = [
            {
                "document_id": chunk.document_id,
                "document_title": chunk.document_title,
                "category": chunk.category,
            }
            for chunk in retrieval_response.results
        ]

        retrieved_context = [
            {
                "document_id": chunk.document_id,
                "document_title": chunk.document_title,
                "category": chunk.category,
                "chunk_index": chunk.chunk_index,
                "content": chunk.content,
                "score": chunk.score,
            }
            for chunk in retrieval_response.results
        ]

        return {
            "question": question,
            "answer": answer,
            "has_context": retrieval_response.has_results,
            "sources": sources,
            "retrieved_context": retrieved_context,
        }
