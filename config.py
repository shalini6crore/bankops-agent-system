from __future__ import annotations

import os
from dataclasses import dataclass


def _env_flag(name: str, default: bool) -> bool:
    raw_value = os.getenv(name, "1" if default else "0")
    return raw_value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class BankOpsSettings:
    """Central project settings for local learning and cloud deployment."""

    project_id: str
    location: str
    dataset_id: str
    raw_logs_table: str
    knowledge_table: str
    embedding_model: str
    worker_model_name: str
    supervisor_model_name: str
    timezone: str
    use_mock_data: bool
    enable_vertex_reasoning: bool

    @property
    def staging_bucket(self) -> str:
        return os.getenv("BANKOPS_STAGING_BUCKET", f"gs://{self.project_id}-agent-staging")

    @property
    def raw_logs_table_fqn(self) -> str:
        return f"`{self.project_id}.{self.dataset_id}.{self.raw_logs_table}`"

    @property
    def knowledge_table_fqn(self) -> str:
        return f"`{self.project_id}.{self.dataset_id}.{self.knowledge_table}`"

    @property
    def embedding_model_fqn(self) -> str:
        return f"`{self.project_id}.{self.dataset_id}.{self.embedding_model}`"


def get_settings() -> BankOpsSettings:
    project_id = os.getenv("BANKOPS_PROJECT_ID", "project-185167ea-45a9-4097-ada")
    location = os.getenv("BANKOPS_LOCATION", "europe-west1")
    dataset_id = os.getenv("BANKOPS_DATASET_ID", "log_anomaly_data")

    return BankOpsSettings(
        project_id=project_id,
        location=location,
        dataset_id=dataset_id,
        raw_logs_table=os.getenv("BANKOPS_RAW_LOGS_TABLE", "raw_logs"),
        knowledge_table=os.getenv("BANKOPS_KNOWLEDGE_TABLE", "agent_knowledge_base"),
        embedding_model=os.getenv("BANKOPS_EMBEDDING_MODEL", "embedding_model"),
        worker_model_name=os.getenv("BANKOPS_WORKER_MODEL", "gemini-1.5-flash"),
        supervisor_model_name=os.getenv("BANKOPS_SUPERVISOR_MODEL", "gemini-1.5-pro"),
        timezone="UTC",
        use_mock_data=_env_flag("BANKOPS_USE_MOCK_DATA", True),
        enable_vertex_reasoning=_env_flag("BANKOPS_ENABLE_VERTEX_REASONING", False),
    )

