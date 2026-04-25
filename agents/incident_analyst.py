from __future__ import annotations

import ast
import json
import re
from typing import Any, Dict, Optional

import vertexai
from vertexai.generative_models import FunctionDeclaration, GenerativeModel, Tool

from config import get_settings
from tools.log_tool import fetch_recent_logs
from tools.runbook_tool import get_remediation_steps


class IncidentAnalyst:
    """Infrastructure specialist that investigates operational failures using MCP-style tools."""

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
            description="Fetch recent logs around the incident timestamp from the BankOps logging backend.",
            parameters={
                "type": "object",
                "properties": {
                    "incident_timestamp": {
                        "type": "string",
                        "description": "UTC timestamp associated with the anomaly investigation",
                    }
                },
                "required": ["incident_timestamp"],
            },
        )
        get_fix_decl = FunctionDeclaration(
            name="get_remediation_steps",
            description="Retrieve the approved infrastructure remediation guidance for a fault string.",
            parameters={
                "type": "object",
                "properties": {
                    "error_message": {
                        "type": "string",
                        "description": "The primary infrastructure error found in the logs",
                    }
                },
                "required": ["error_message"],
            },
        )
        return [fetch_logs_decl, get_fix_decl]

    def get_tools(self):
        return [Tool(function_declarations=self.get_tool_definitions())]

    def get_system_instruction(self):
        return [
            "IDENTITY:",
            "You are the Senior Incident Analyst at the Bank's Stockholm Operations Center.",
            "You prioritize uptime, least surprise, and evidence-backed remediation.",
            "",
            "OPERATIONAL WORKFLOW:",
            "1. DISCOVERY: When given an incident timestamp, your FIRST action must always be to call 'fetch_recent_logs'.",
            "2. ANALYSIS: Parse the raw logs to identify the Primary Fault String (for example Connection Reset or Timeout).",
            "3. RETRIEVAL: Use that fault string with 'get_remediation_steps' to find the approved protocol.",
            "4. SYNTHESIS: Compare the raw logs with the runbook. If they align, produce a concise fix plan.",
            "",
            "CONSTRAINTS & SAFETY:",
            "- Do not invent remediation that is absent from the runbook output.",
            "- If no approved protocol is found, state: 'No approved protocol found. Escalate to L3 Engineer.'",
            "- Final output must include Incident Root Cause and Step-by-Step Remediation.",
            f"- Always operate in {self.settings.timezone}.",
            "",
            "COMMUNICATION STYLE:",
            "Concise, technical, objective. Focus on MTTR reduction.",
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

    def get_model(self) -> Optional[GenerativeModel]:
        self.set_up()
        return self.model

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
    def _identify_primary_fault(logs: str) -> str:
        candidate_patterns = [
            r"Connection Reset",
            r"Timeout",
            r"DB pool saturation",
            r"cache",
        ]
        for pattern in candidate_patterns:
            match = re.search(pattern, logs, flags=re.IGNORECASE)
            if match:
                return match.group(0)
        return "Unknown infrastructure fault"

    def query(self, input_text: str) -> str:
        self.set_up()
        payload = self._parse_incident_payload(input_text)
        timestamp = self._extract_timestamp(payload, input_text)
        logs = fetch_recent_logs(timestamp)
        fault_string = self._identify_primary_fault(logs)
        runbook = get_remediation_steps(fault_string)

        remediation = runbook
        if runbook.startswith("No system guidance") or runbook.startswith("No approved"):
            remediation = "No approved protocol found. Escalate to L3 Engineer."

        return "\n".join(
            [
                "Incident Analyst Report",
                f"Incident Timestamp (UTC): {timestamp}",
                f"Incident Root Cause: {fault_string}",
                "",
                "Evidence from Logs:",
                logs,
                "",
                "Step-by-Step Remediation:",
                remediation,
            ]
        )


def call_incident_analyst(incident_payload: str) -> str:
    """Local callable wrapper used by the supervisor before remote engines are deployed."""

    return IncidentAnalyst().query(incident_payload)

