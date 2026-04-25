from __future__ import annotations

import ast
import json
from typing import Any, Dict

from tools.actions import create_incident_ticket, notify_security_lead


class BankOpsActor:
	"""A dry-run action agent that turns approved analyst outputs into operational follow-ups."""

	def __init__(self, *_args, **_kwargs):
		self._is_ready = False

	def set_up(self):
		self._is_ready = True
		return self

	@staticmethod
	def _parse_request(input_text: str) -> Dict[str, Any]:
		try:
			return json.loads(input_text)
		except json.JSONDecodeError:
			try:
				parsed = ast.literal_eval(input_text)
				return parsed if isinstance(parsed, dict) else {"summary": input_text}
			except (ValueError, SyntaxError):
				return {"summary": input_text}

	@staticmethod
	def _infer_action_from_report(report_text: str) -> str:
		lowered = report_text.lower()
		security_markers = [
			"selected specialist: security analyst",
			"security analyst report",
			"unauthorized",
			"401",
			"credential",
		]
		if any(marker in lowered for marker in security_markers):
			return "notify_security_lead"
		return "create_incident_ticket"

	@staticmethod
	def _build_action_payload_from_report(report_text: str) -> Dict[str, Any]:
		action = BankOpsActor._infer_action_from_report(report_text)
		if action == "notify_security_lead":
			return {
				"action": "notify_security_lead",
				"summary": report_text,
			}
		return {
			"action": "create_incident_ticket",
			"title": "BankOps investigation follow-up",
			"severity": "medium",
			"summary": report_text,
		}

	def query(self, input_text: str) -> str:
		self.set_up()
		payload = self._parse_request(input_text)
		report_text = payload.get("analyst_report")
		if report_text and "action" not in payload:
			payload = self._build_action_payload_from_report(str(report_text))
		action = payload.get("action", "create_incident_ticket")

		if action == "notify_security_lead":
			return notify_security_lead(payload.get("summary", "No summary provided."))

		return create_incident_ticket(
			title=payload.get("title", "BankOps investigation follow-up"),
			summary=payload.get("summary", "No summary provided."),
			severity=payload.get("severity", "medium"),
		)

