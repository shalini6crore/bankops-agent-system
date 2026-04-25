from pathlib import Path

from google.cloud import bigquery

from config import get_settings


ROOT_DIR = Path(__file__).resolve().parents[1]
KNOWLEDGE_DIR = ROOT_DIR / "knowledge"


def load_and_embed() -> None:
    settings = get_settings()
    client = bigquery.Client(project=settings.project_id)
    files = {
        "SYSTEM": KNOWLEDGE_DIR / "system_incidents.md",
        "SECURITY": KNOWLEDGE_DIR / "security_policies.md",
    }

    delete_sql = f"DELETE FROM {settings.knowledge_table_fqn} WHERE TRUE"
    client.query(delete_sql).result()
    print("🧹 Cleaned existing knowledge base.")

    insert_sql = f"""
        INSERT INTO {settings.knowledge_table_fqn} (doc_category, content, embedding)
        SELECT
            @doc_category AS doc_category,
            content,
            ml_generate_embedding_result AS embedding
        FROM ML.GENERATE_EMBEDDING(
            MODEL {settings.embedding_model_fqn},
            (SELECT @content AS content),
            STRUCT('RETRIEVAL_DOCUMENT' AS task_type)
        )
    """

    for category, file_path in files.items():
        content = file_path.read_text(encoding="utf-8")
        job_config = bigquery.QueryJobConfig(
            query_parameters=[
                bigquery.ScalarQueryParameter("doc_category", "STRING", category),
                bigquery.ScalarQueryParameter("content", "STRING", content),
            ]
        )
        print(f"🧠 Embedding {file_path.name} into {category} category...")
        client.query(insert_sql, job_config=job_config).result()

    print("✅ Knowledge Base is now fully vectorized and ready for the agents!")


if __name__ == "__main__":
    load_and_embed()
