from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4


def create_incident_ticket(title: str, summary: str, severity: str = "medium") -> str:
	"""Create a dry-run incident ticket payload for learning and integration testing."""

	ticket_id = f"INC-{uuid4().hex[:8].upper()}"
	created_at = datetime.now(timezone.utc).isoformat()
	return (
		f"Created dry-run incident ticket {ticket_id}\n"
		f"Severity: {severity}\n"
		f"Created At (UTC): {created_at}\n"
		f"Title: {title}\n"
		f"Summary: {summary}"
	)


def notify_security_lead(alert_summary: str) -> str:
	"""Return the message that would be sent to the security lead in a real system."""

	created_at = datetime.now(timezone.utc).isoformat()
	return (
		"Security lead notification prepared (dry-run)\n"
		f"Queued At (UTC): {created_at}\n"
		f"Alert Summary: {alert_summary}"
	)

