
import json
from datetime import datetime, timezone
from pathlib import Path

from backend.app.config.settings import get_settings
from backend.app.retrieval.embedding_service import EmbeddingService
from backend.app.retrieval.search_service import SearchService
from backend.app.retrieval.vector_store import VectorStore

from evaluation.dataset_loader import load_evaluation_dataset
from evaluation.runner import run_evaluation


REPORTS_DIRECTORY = Path(__file__).parent / "reports"


def main() -> None:
    """Run retrieval evaluation and save a JSON report."""

    settings = get_settings()

    embedding_service = None
    vector_store = None

    try:
        print("Loading evaluation dataset...")

        dataset = load_evaluation_dataset()

        print(f"Dataset: {dataset['dataset_name']}")
        print(f"Evaluation cases: {len(dataset['cases'])}")

        print("\nInitializing embedding model...")

        embedding_service = EmbeddingService(
            device="cpu"
        )

        print("Embedding model initialized.")

        print("\nConnecting to existing Qdrant collection...")

        vector_store = VectorStore(
            storage_path=settings.qdrant_storage_path,
            embedding_dimension=embedding_service.embedding_dimension,
        )

        print("Qdrant connection initialized.")

        search_service = SearchService(
            embedding_service=embedding_service,
            vector_store=vector_store,
        )

        print("\nRunning retrieval evaluation...")

        report = run_evaluation(
            search_service=search_service,
            dataset=dataset,
            k=5,
        )

        REPORTS_DIRECTORY.mkdir(
            parents=True,
            exist_ok=True,
        )

        timestamp = datetime.now(
            timezone.utc
        ).strftime("%Y%m%d_%H%M%S")

        report_path = (
            REPORTS_DIRECTORY
            / f"rag_evaluation_{timestamp}.json"
        )

        with report_path.open(
            "w",
            encoding="utf-8",
        ) as file:
            json.dump(
                report,
                file,
                indent=4,
                ensure_ascii=False,
            )

        print("\nEvaluation completed successfully.")

        print("\nEvaluation Summary")
        print("------------------")

        summary = report["summary"]

        print(
            "Answerable cases:",
            summary["answerable_cases"],
        )

        print(
            "Unsupported cases:",
            summary["unsupported_cases"],
        )

        print(
            "Context prediction accuracy:",
            summary["context_prediction_accuracy"],
        )

        print(
            "Unsupported retrieval false positives:",
            summary["unsupported_retrieval_false_positives"],
        )

        print(
            "Average Precision@5:",
            summary["average_precision_at_k"],
        )

        print(
            "Average Recall@5:",
            summary["average_recall_at_k"],
        )

        print(
            "Average MRR:",
            summary["average_mrr"],
        )

        print("\nReport saved to:")
        print(report_path)

    finally:
        if vector_store is not None:
            vector_store.close()


if __name__ == "__main__":
    main()
