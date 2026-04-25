# BankOps Investigator

A learning-focused, Blueprint-aligned prototype of a multi-agent AIOps system for banking incident investigation.

## What this project demonstrates
- A **Supervisor → Specialist** agent pattern in `agents/`.
- A separation between **agent reasoning** and **tool execution**.
- A local **mock learning mode** first, with a path to **Vertex AI Reasoning Engine** deployment later.
- BigQuery-backed **RAG-style knowledge retrieval** for runbooks and security policy.
- Terraform-managed cloud resources in `terraform/`.

## Repo map
- `main.py` — local demo runner for one infrastructure incident and one security incident.
- `config.py` — shared settings from environment variables.
- `agents/supervisor.py` — routes incidents to the right specialist.
- `agents/incident_analyst.py` — infrastructure investigation workflow.
- `agents/security_analyst.py` — security investigation workflow.
- `agents/actor.py` — dry-run action layer for tickets/notifications.
- `tools/log_tool.py` — BigQuery log access with mock fallback.
- `tools/runbook_tool.py` — BigQuery vector retrieval with mock fallback.
- `scripts/load_knowledge.py` — loads `knowledge/*.md` into BigQuery embeddings.
- `scripts/deploy_analyst.py` / `scripts/deploy_agents.py` — package agents for Reasoning Engine.
- `terraform/main.tf` — dataset, connection, embedding model routine, and staging bucket.

## Why there are two runtime modes
### 1. Local learning mode
Default behavior:
- `BANKOPS_USE_MOCK_DATA=1`
- `BANKOPS_ENABLE_VERTEX_REASONING=0`

This mode exists so a beginner can understand the architecture without needing GCP credentials, Terraform, or BigQuery data first.

### 2. Cloud mode
Used after Terraform and credentials are ready.
In this mode:
- tools query BigQuery,
- deployment scripts package agents into Vertex AI Reasoning Engine,
- the same agent lifecycle (`__init__`, `set_up`, `query`) is preserved.

## Learning architecture walkthrough
1. `main.py` creates incident payloads.
2. `BankOpsSupervisor.resolve(...)` decides whether the issue looks like infrastructure or security.
3. The supervisor calls the relevant specialist wrapper.
4. The specialist:
   - fetches logs,
   - extracts a fault/security signal,
   - retrieves approved guidance,
   - synthesizes a final report.
5. `agents/actor.py` maps the specialist report into a dry-run action:
   - infrastructure reports create an incident ticket,
   - security reports prepare a security-lead notification.

## Why the project uses UTC and `europe-west1`
- The Blueprint calls for banking-style operational discipline.
- UTC avoids timezone ambiguity in incident timelines.
- `europe-west1` is kept consistent across Python and Terraform so model and data resources stay aligned.
- The code references Stockholm/European operations to teach the idea of sovereign-region awareness for regulated workloads.

## Least privilege in this repo
- `IncidentAnalyst` can use system log + system runbook patterns.
- `SecurityAnalyst` can use log + security policy patterns.
- The action layer is separate from the analysts so analysis is not tightly coupled to actuation.

## Quick start
Recommended: Python 3.10+ (the local environment inspected during implementation showed Python 3.9 warnings from Google libraries).

Install dependencies:
```bash
python3 -m pip install -r requirements.txt
```

Run the local demo:
```bash
python3 main.py
```

Run tests:
```bash
python3 -m unittest discover -s tests
```

## Environment variables
Optional overrides:
- `BANKOPS_PROJECT_ID`
- `BANKOPS_LOCATION`
- `BANKOPS_DATASET_ID`
- `BANKOPS_RAW_LOGS_TABLE`
- `BANKOPS_KNOWLEDGE_TABLE`
- `BANKOPS_EMBEDDING_MODEL`
- `BANKOPS_WORKER_MODEL`
- `BANKOPS_SUPERVISOR_MODEL`
- `BANKOPS_STAGING_BUCKET`
- `BANKOPS_USE_MOCK_DATA`
- `BANKOPS_ENABLE_VERTEX_REASONING`

## Cloud workflow
1. Provision infrastructure with Terraform.
2. Load knowledge into BigQuery:
```bash
python3 scripts/load_knowledge.py
```
3. Deploy one worker:
```bash
python3 scripts/deploy_analyst.py
```
4. Deploy supervisor + all specialists:
```bash
python3 scripts/deploy_agents.py
```
5. Invoke deployed engines (remote call path):
```bash
python3 scripts/invoke_deployed_agents.py --list
python3 scripts/invoke_deployed_agents.py --engine supervisor
```

## Important learning note about remote A2A
The Blueprint wants supervisor-to-specialist remote calls through deployed Reasoning Engines.
The installed SDK version available during implementation exposes `ReasoningEngine.create(...)`, but did not expose a simple remote `query()` helper on the `ReasoningEngine` client object during inspection.
So this repo currently teaches the architecture with **local callable wrappers** for routing, while still packaging each agent as a deployable managed resource.
That makes the design teachable now and keeps the code ready for a future remote invocation upgrade.

