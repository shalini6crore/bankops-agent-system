from __future__ import annotations

import vertexai
from vertexai.generative_models import FunctionDeclaration, GenerativeModel, Tool

from agents.incident_analyst import call_incident_analyst
from agents.security_analyst import call_security_analyst
from config import get_settings


class BankOpsSupervisor:
    """Supervisor-worker dispatcher that chooses the right analyst for each incident."""

    def __init__(self, project_id=None, location=None):
        settings = get_settings()
        self.project_id = project_id or settings.project_id
        self.location = location or settings.location
        self.settings = settings
        self.model = None
        self._is_ready = False

    def get_tool_definitions(self):
        return [
            FunctionDeclaration(
                name="call_incident_analyst",
                description="Delegate infrastructure-focused incidents to the Incident Analyst.",
                parameters={
                    "type": "object",
                    "properties": {
                        "incident_payload": {
                            "type": "string",
                            "description": "The incident report serialized as text",
                        }
                    },
                    "required": ["incident_payload"],
                },
            ),
            FunctionDeclaration(
                name="call_security_analyst",
                description="Delegate access and security incidents to the Security Analyst.",
                parameters={
                    "type": "object",
                    "properties": {
                        "incident_payload": {
                            "type": "string",
                            "description": "The incident report serialized as text",
                        }
                    },
                    "required": ["incident_payload"],
                },
            ),
        ]

    def get_tools(self):
        return [Tool(function_declarations=self.get_tool_definitions())]

    def get_system_instruction(self):
        return [
            "You are the Chief BankOps Dispatcher.",
            "Your role is to orchestrate the investigation of banking incidents.",
            "1. Inspect the incident summary for intent.",
            "2. Route infrastructure and performance issues to the Incident Analyst.",
            "3. Route authentication, unauthorized access, or attack-like activity to the Security Analyst.",
            "4. Present the selected specialist report back to the engineering team.",
            f"5. Keep all timestamps in {self.settings.timezone}.",
        ]

    def set_up(self):
        if self._is_ready:
            return self

        if self.settings.enable_vertex_reasoning:
            vertexai.init(project=self.project_id, location=self.location)
            self.model = GenerativeModel(
                model_name=self.settings.supervisor_model_name,
                tools=self.get_tools(),
                system_instruction=self.get_system_instruction(),
            )

        self._is_ready = True
        return self

    @staticmethod
    def _route_incident(raw_incident_json: str) -> str:
        lowered = raw_incident_json.lower()
        security_keywords = [
            "unauthorized",
            "credential",
            "attack",
            "security",
            "authentication",
            "401",
        ]
        if any(keyword in lowered for keyword in security_keywords):
            return "security"
        return "incident"

    def query(self, raw_incident_json: str) -> str:
        self.set_up()
        route = self._route_incident(raw_incident_json)

        if route == "security":
            specialist_name = "Security Analyst"
            specialist_report = call_security_analyst(raw_incident_json)
        else:
            specialist_name = "Incident Analyst"
            specialist_report = call_incident_analyst(raw_incident_json)

        return "\n".join(
            [
                "BankOps Supervisor Resolution",
                f"Selected Specialist: {specialist_name}",
                "",
                specialist_report,
            ]
        )

    def resolve(self, raw_incident_json: str) -> str:
        return self.query(raw_incident_json)

