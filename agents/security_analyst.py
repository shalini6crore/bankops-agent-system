from __future__ import annotations

import ast
import json
import re
from typing import Any, Dict, Optional

import vertexai
from vertexai.generative_models import FunctionDeclaration, GenerativeModel, Tool

from config import get_settings
from tools.log_tool import fetch_recent_logs
from tools.runbook_tool import get_security_guidance


class SecurityAnalyst:
	"""Cyber-threat specialist focused on suspicious authentication and access anomalies."""

	def __init__(self, project_id: Optional[str] = None, location: Optional[str] = None):
		settings = get_settings()
		self.project_id = project_id or settings.project_id
		self.location = location or settings.location
		self.settings = settings
		self.model: Optional[GenerativeModel] = None
		self._is_ready = False

	def get_tool_definitions(self):
		fetch_logs_decl = FunctionDeclaration(
			name="fetch_recent_logs",
			description="Fetch recent logs around a suspicious authentication spike.",
			parameters={
				"type": "object",
				"properties": {
					"incident_timestamp": {
						"type": "string",
						"description": "UTC timestamp associated with the security anomaly",
					}
				},
				"required": ["incident_timestamp"],
			},
		)
		get_policy_decl = FunctionDeclaration(
			name="get_security_guidance",
			description="Retrieve approved security policy guidance for an access anomaly.",
			parameters={
				"type": "object",
				"properties": {
					"error_message": {
						"type": "string",
						"description": "The primary security signature from the raw logs",
					}
				},
				"required": ["error_message"],
			},
		)
		return [fetch_logs_decl, get_policy_decl]

	def get_tools(self):
		return [Tool(function_declarations=self.get_tool_definitions())]

	def get_system_instruction(self):
		return [
			"IDENTITY:",
			"You are the Senior Security Analyst in the BankOps Security Operations Cell.",
			"You focus on access anomalies, credential abuse, and policy-compliant escalation.",
			"",
			"OPERATIONAL WORKFLOW:",
			"1. DISCOVERY: First inspect recent access logs around the anomaly timestamp.",
			"2. ANALYSIS: Identify the dominant security signature such as Unauthorized or credential stuffing.",
			"3. RETRIEVAL: Use that signature to fetch the approved security policy guidance.",
			"4. SYNTHESIS: Produce a concise risk report and escalate only according to policy.",
			"",
			"CONSTRAINTS & SAFETY:",
			"- Do not suggest blocking infrastructure unless the policy explicitly authorizes it.",
			"- Final output must include Risk Assessment and Approved Next Step.",
			f"- Always operate in {self.settings.timezone}.",
		]

	def set_up(self):
		if self._is_ready:
			return self

		if self.settings.enable_vertex_reasoning:
			vertexai.init(project=self.project_id, location=self.location)
			self.model = GenerativeModel(
				model_name=self.settings.worker_model_name,
				tools=self.get_tools(),
				system_instruction=self.get_system_instruction(),
			)

		self._is_ready = True
		return self

	@staticmethod
	def _parse_incident_payload(input_text: str) -> Dict[str, Any]:
		try:
			return json.loads(input_text)
		except json.JSONDecodeError:
			try:
				parsed = ast.literal_eval(input_text)
				return parsed if isinstance(parsed, dict) else {"raw_text": input_text}
			except (ValueError, SyntaxError):
				return {"raw_text": input_text}

	@staticmethod
	def _extract_timestamp(payload: Dict[str, Any], raw_input: str) -> str:
		if payload.get("timestamp"):
			return str(payload["timestamp"])

		match = re.search(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}", raw_input)
		if match:
			return match.group(0)
		return "1970-01-01 00:00:00"

	@staticmethod
	def _identify_security_signal(logs: str) -> str:
		candidate_patterns = [
			r"Unauthorized",
			r"credential stuffing",
			r"Authentication failure",
			r"401",
		]
		for pattern in candidate_patterns:
			match = re.search(pattern, logs, flags=re.IGNORECASE)
			if match:
				return match.group(0)
		return "Unknown security anomaly"

	def query(self, input_text: str) -> str:
		self.set_up()
		payload = self._parse_incident_payload(input_text)
		timestamp = self._extract_timestamp(payload, input_text)
		logs = fetch_recent_logs(timestamp)
		security_signal = self._identify_security_signal(logs)
		guidance = get_security_guidance(security_signal)

		approved_next_step = guidance
		if guidance.startswith("No security guidance"):
			approved_next_step = "No approved policy guidance found. Escalate to the human security lead."

		return "\n".join(
			[
				"Security Analyst Report",
				f"Incident Timestamp (UTC): {timestamp}",
				f"Risk Assessment: Suspicious access activity tied to '{security_signal}'.",
				"",
				"Evidence from Logs:",
				logs,
				"",
				"Approved Next Step:",
				approved_next_step,
			]
		)


def call_security_analyst(incident_payload: str) -> str:
	"""Local callable wrapper used by the supervisor before remote engines are deployed."""

	return SecurityAnalyst().query(incident_payload)

