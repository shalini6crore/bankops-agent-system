import os
from pathlib import Path

import vertexai
from vertexai.preview import reasoning_engines

from agents.incident_analyst import IncidentAnalyst
from config import get_settings


ROOT_DIR = Path(__file__).resolve().parents[1]


def deploy() -> str:
    os.chdir(ROOT_DIR)
    settings = get_settings()
    vertexai.init(
        project=settings.project_id,
        location=settings.location,
        staging_bucket=settings.staging_bucket,
    )

    print("🚢 Packaging and deploying IncidentAnalyst to Managed Reasoning Engine...")
    analyst_instance = IncidentAnalyst(project_id=settings.project_id, location=settings.location)

    remote_agent = reasoning_engines.ReasoningEngine.create(
        analyst_instance,
        display_name="BankOps-Incident-Analyst",
        description="Managed specialist for infrastructure log analysis",
        requirements=str(ROOT_DIR / "requirements.txt"),
        extra_packages=[
            "agents",
            "tools",
            "config.py",
            "knowledge",
        ],
    )

    resource_file = ROOT_DIR / "agents" / "incident_analyst_resource_id.txt"
    resource_file.write_text(remote_agent.resource_name, encoding="utf-8")

    print("✅ Deployment Successful!")
    print(f"📍 Resource Name: {remote_agent.resource_name}")
    print(f"📝 Saved to: {resource_file}")
    return remote_agent.resource_name


if __name__ == "__main__":
    deploy()
