from __future__ import annotations

from typing import List, Tuple

from config import get_settings

try:
    from google.cloud import bigquery
except ImportError:  # pragma: no cover - exercised only when dependency is absent.
    bigquery = None


_MOCK_LOG_WINDOWS = {
    "2008-11-09 21:00:00": [
        ("2008-11-09 20:59:58+00:00", "WARNING", "DB pool saturation detected on payments-primary."),
        ("2008-11-09 20:59:56+00:00", "ERROR", "Connection Reset while reading from session store."),
        ("2008-11-09 20:59:53+00:00", "ERROR", "Connection Reset while reading from session store."),
        ("2008-11-09 20:59:50+00:00", "INFO", "Retry backlog climbing above normal operating window."),
    ],
    "2008-11-09 21:05:00": [
        ("2008-11-09 21:04:59+00:00", "WARNING", "401 Unauthorized burst from origin 10.4.5.99."),
        ("2008-11-09 21:04:56+00:00", "ERROR", "Unauthorized login attempt for user svc-payments."),
        ("2008-11-09 21:04:54+00:00", "ERROR", "Unauthorized login attempt for user svc-payments."),
        ("2008-11-09 21:04:50+00:00", "INFO", "Authentication failure rate crossed alert threshold."),
    ],
}


def _format_log_lines(rows: List[Tuple[str, str, str]]) -> str:
    return "\n".join(f"[{timestamp}] {level}: {content}" for timestamp, level, content in rows)


def _get_mock_logs(timestamp: str) -> str:
    for known_timestamp, rows in _MOCK_LOG_WINDOWS.items():
        if timestamp.startswith(known_timestamp[:16]) or timestamp == known_timestamp:
            return _format_log_lines(rows)

    default_rows = [
        (f"{timestamp}+00:00", "INFO", "No exact mock window found; returning a neutral baseline sample."),
        (f"{timestamp}+00:00", "WARNING", "Timeout observed but no domain-specific signature matched."),
    ]
    return _format_log_lines(default_rows)


def fetch_recent_logs(timestamp: str, limit: int = 10) -> str:
    """Fetch logs from BigQuery, or fall back to deterministic mock data for local learning."""

    settings = get_settings()
    if settings.use_mock_data or bigquery is None:
        return _get_mock_logs(timestamp)

    client = bigquery.Client(project=settings.project_id)
    sql = f"""
        SELECT timestamp, level, content
        FROM {settings.raw_logs_table_fqn}
        WHERE timestamp <= TIMESTAMP(@incident_timestamp)
        ORDER BY timestamp DESC
        LIMIT @limit
    """
    query_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("incident_timestamp", "STRING", timestamp),
            bigquery.ScalarQueryParameter("limit", "INT64", limit),
        ]
    )
    results = client.query(sql, job_config=query_config).result()
    log_summary = "\n".join(
        f"[{row.timestamp}] {row.level}: {row.content}" for row in results
    )
    return log_summary if log_summary else "No logs found for this window."
