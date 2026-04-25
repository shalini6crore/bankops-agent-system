from __future__ import annotations

from pathlib import Path

from config import get_settings

try:
    from google.cloud import bigquery
except ImportError:  # pragma: no cover - exercised only when dependency is absent.
    bigquery = None


_KNOWLEDGE_DIR = Path(__file__).resolve().parents[1] / "knowledge"
_KNOWLEDGE_FILES = {
    "SYSTEM": _KNOWLEDGE_DIR / "system_incidents.md",
    "SECURITY": _KNOWLEDGE_DIR / "security_policies.md",
}


def _read_local_knowledge(doc_category: str) -> str:
    knowledge_path = _KNOWLEDGE_FILES[doc_category]
    return knowledge_path.read_text(encoding="utf-8").strip()


def search_knowledge_base(search_query: str, doc_category: str) -> str:
    """Query the BankOps knowledge base with BigQuery vector search or a local file fallback."""

    settings = get_settings()
    if settings.use_mock_data or bigquery is None:
        content = _read_local_knowledge(doc_category)
        lowered_query = search_query.lower()
        if doc_category == "SYSTEM" and any(token in lowered_query for token in ("connection reset", "timeout", "cache")):
            return content
        if doc_category == "SECURITY" and any(token in lowered_query for token in ("unauthorized", "credential", "attack")):
            return content
        return f"No {doc_category.lower()} guidance matched the query: {search_query}"

    client = bigquery.Client(project=settings.project_id)
    sql = f"""
        SELECT content
        FROM {settings.knowledge_table_fqn}
        WHERE doc_category = @doc_category
        ORDER BY ML.DISTANCE(
            embedding,
            (
                SELECT ml_generate_embedding_result
                FROM ML.GENERATE_EMBEDDING(
                    MODEL {settings.embedding_model_fqn},
                    (SELECT @search_query AS content),
                    STRUCT('RETRIEVAL_QUERY' AS task_type)
                )
            ),
            'COSINE'
        ) ASC
        LIMIT 1
    """
    query_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("doc_category", "STRING", doc_category),
            bigquery.ScalarQueryParameter("search_query", "STRING", search_query),
        ]
    )
    results = client.query(sql, job_config=query_config).result()
    for row in results:
        return row.content
    return f"No {doc_category.lower()} guidance found for this error."


def get_remediation_steps(error_message: str) -> str:
    """Return the closest system runbook entry for an infrastructure fault string."""

    return search_knowledge_base(search_query=error_message, doc_category="SYSTEM")


def get_security_guidance(error_message: str) -> str:
    """Return the closest security policy entry for an access-related fault string."""

    return search_knowledge_base(search_query=error_message, doc_category="SECURITY")
