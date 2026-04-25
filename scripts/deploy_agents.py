import json
import os
from pathlib import Path

import vertexai
from vertexai.preview import reasoning_engines

from agents.incident_analyst import IncidentAnalyst
from agents.security_analyst import SecurityAnalyst
from agents.supervisor import BankOpsSupervisor
from config import get_settings


ROOT_DIR = Path(__file__).resolve().parents[1]


def _deploy_engine(instance, display_name: str, description: str) -> str:
    remote_engine = reasoning_engines.ReasoningEngine.create(
        instance,
        display_name=display_name,
        description=description,
        requirements=str(ROOT_DIR / "requirements.txt"),
        extra_packages=[
            "agents",
            "tools",
            "config.py",
            "knowledge",
        ],
    )
    return remote_engine.resource_name


def deploy_all() -> dict:
    os.chdir(ROOT_DIR)
    settings = get_settings()
    vertexai.init(
        project=settings.project_id,
        location=settings.location,
        staging_bucket=settings.staging_bucket,
    )

    print("🚢 Deploying BankOps Supervisor + Specialists to Vertex AI Reasoning Engine...")

    resources = {
        "incident_analyst": _deploy_engine(
            IncidentAnalyst(settings.project_id, settings.location),
            display_name="BankOps-Incident-Analyst",
            description="Managed specialist for infrastructure log analysis",
        ),
        "security_analyst": _deploy_engine(
            SecurityAnalyst(settings.project_id, settings.location),
            display_name="BankOps-Security-Analyst",
            description="Managed specialist for security anomaly investigation",
        ),
        "supervisor": _deploy_engine(
            BankOpsSupervisor(settings.project_id, settings.location),
            display_name="BankOps-Supervisor",
            description="Managed dispatcher for BankOps specialist routing",
        ),
    }

    resource_file = ROOT_DIR / "agents" / "reasoning_engine_resources.json"
    resource_file.write_text(json.dumps(resources, indent=2), encoding="utf-8")

    print("✅ Deployment Complete!")
    print(json.dumps(resources, indent=2))
    print(f"📝 Saved to: {resource_file}")
    return resources


if __name__ == "__main__":
    deploy_all()
