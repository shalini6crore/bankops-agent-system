import unittest

from agents.actor import BankOpsActor
from agents.incident_analyst import call_incident_analyst
from agents.security_analyst import call_security_analyst
from agents.supervisor import BankOpsSupervisor
from tools.log_tool import fetch_recent_logs
from tools.runbook_tool import get_remediation_steps, get_security_guidance


class BankOpsFlowTests(unittest.TestCase):
    def test_log_tool_returns_infrastructure_mock_window(self):
        logs = fetch_recent_logs("2008-11-09 21:00:00")
        self.assertIn("Connection Reset", logs)

    def test_log_tool_returns_security_mock_window(self):
        logs = fetch_recent_logs("2008-11-09 21:05:00")
        self.assertIn("Unauthorized", logs)

    def test_runbook_tool_returns_system_guidance(self):
        guidance = get_remediation_steps("Connection Reset")
        self.assertIn("graceful restart", guidance)

    def test_runbook_tool_returns_security_guidance(self):
        guidance = get_security_guidance("Unauthorized")
        self.assertIn("notify the security lead", guidance)

    def test_incident_analyst_generates_report(self):
        report = call_incident_analyst(
            str(
                {
                    "timestamp": "2008-11-09 21:00:00",
                    "anomaly": "Log volume spike",
                    "details": "Actual: 58 logs | Expected Max: 43.51",
                }
            )
        )
        self.assertIn("Incident Analyst Report", report)
        self.assertIn("Incident Root Cause", report)
        self.assertIn("Step-by-Step Remediation", report)

    def test_security_analyst_generates_report(self):
        report = call_security_analyst(
            str(
                {
                    "timestamp": "2008-11-09 21:05:00",
                    "anomaly": "Unauthorized access spike",
                    "details": "401 errors clustered from one origin.",
                }
            )
        )
        self.assertIn("Security Analyst Report", report)
        self.assertIn("Risk Assessment", report)
        self.assertIn("Approved Next Step", report)

    def test_supervisor_routes_infrastructure_case(self):
        supervisor = BankOpsSupervisor()
        report = supervisor.resolve(
            str(
                {
                    "timestamp": "2008-11-09 21:00:00",
                    "anomaly": "Log volume spike",
                    "details": "Actual: 58 logs | Expected Max: 43.51",
                }
            )
        )
        self.assertIn("Selected Specialist: Incident Analyst", report)

    def test_supervisor_routes_security_case(self):
        supervisor = BankOpsSupervisor()
        report = supervisor.resolve(
            str(
                {
                    "timestamp": "2008-11-09 21:05:00",
                    "anomaly": "Unauthorized access spike",
                    "details": "401 errors clustered from one origin.",
                }
            )
        )
        self.assertIn("Selected Specialist: Security Analyst", report)

    def test_actor_can_create_dry_run_ticket(self):
        actor = BankOpsActor()
        result = actor.query('{"title": "Database saturation", "summary": "Create follow-up", "severity": "high"}')
        self.assertIn("Created dry-run incident ticket", result)

    def test_actor_can_prepare_security_notification(self):
        actor = BankOpsActor()
        result = actor.query('{"action": "notify_security_lead", "summary": "Unauthorized burst detected"}')
        self.assertIn("Security lead notification prepared", result)

    def test_actor_infers_ticket_action_from_infrastructure_report(self):
        supervisor = BankOpsSupervisor()
        report = supervisor.resolve(
            str(
                {
                    "timestamp": "2008-11-09 21:00:00",
                    "anomaly": "Log volume spike",
                    "details": "Actual: 58 logs | Expected Max: 43.51",
                }
            )
        )
        actor = BankOpsActor()
        action_output = actor.query(str({"analyst_report": report}))
        self.assertIn("Created dry-run incident ticket", action_output)

    def test_actor_infers_security_notification_from_security_report(self):
        supervisor = BankOpsSupervisor()
        report = supervisor.resolve(
            str(
                {
                    "timestamp": "2008-11-09 21:05:00",
                    "anomaly": "Unauthorized access spike",
                    "details": "401 errors clustered from one origin.",
                }
            )
        )
        actor = BankOpsActor()
        action_output = actor.query(str({"analyst_report": report}))
        self.assertIn("Security lead notification prepared", action_output)


if __name__ == "__main__":
    unittest.main()

