import json

from agents.actor import BankOpsActor
from agents.supervisor import BankOpsSupervisor
from config import get_settings


def run_local_demo() -> None:
    settings = get_settings()
    supervisor = BankOpsSupervisor(settings.project_id, settings.location)
    actor = BankOpsActor()

    incidents = [
        {
            "timestamp": "2008-11-09 21:00:00",
            "anomaly": "Log volume spike",
            "details": "Actual: 58 logs | Expected Max: 43.51",
        },
        {
            "timestamp": "2008-11-09 21:05:00",
            "anomaly": "Unauthorized access spike",
            "details": "401 errors clustered from one origin.",
        },
    ]

    for incident in incidents:
        resolution = supervisor.resolve(str(incident))
        print("\n--- FINAL BANKOPS RESOLUTION ---")
        print(resolution)

        action_output = actor.query(json.dumps({"analyst_report": resolution}))
        print("\n--- DRY-RUN ACTION OUTPUT ---")
        print(action_output)


if __name__ == "__main__":
    run_local_demo()
