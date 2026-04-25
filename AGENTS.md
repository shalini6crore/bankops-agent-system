# AGENTS.md - BankOps Investigator Guide for AI Coding Agents

## Architecture Overview

**BankOps Investigator** is a multi-agent AIOps system for banking incident investigation. It demonstrates the shift from anomaly detection (statistical) to incident investigation (agentic reasoning) with a focus on banking-grade compliance, infrastructure-as-code, and managed cloud deployment.

### Core Principles
- **Interface-First**: Agents declare `FunctionDeclaration` schemas for tools before executing them
- **Specialist Pattern**: Supervisor routes to Infrastructure (IncidentAnalyst) or Security (SecurityAnalyst) specialists
- **Dual Runtime Modes**: Local mock mode for learning; cloud mode with Vertex AI for production
- **Least Privilege**: Each analyst sees only domain-relevant tools and knowledge
- **Banking Compliance**: UTC timestamps, sovereign region (`europe-west1`), explicit environment separation

---

## Big Picture Architecture

### The Investigation Lifecycle
```
Incident → Supervisor (Intent Router) → Specialist Selection
                                      ↓
                        Infrastructure Path     Security Path
                              ↓                      ↓
                    Fetch Logs → Extract Fault → Retrieve Runbook → Synthesize Fix
                    Fetch Logs → Extract Signal → Retrieve Policy → Synthesize Risk Report
```

### Key Design Decisions

**1. Supervisor-Worker Routing (Not Monolithic)**
- Why: Banking incidents fall into operational vs. security domains. A monolithic system mixing concerns violates least-privilege.
- Where: `agents/supervisor.py` inspects incident keywords (e.g., "401", "Unauthorized") and delegates to specialists.
- Impact: Each specialist sees only relevant logs and knowledge, reducing hallucination and compliance risk.

**2. Local Mock + Cloud Dual Mode**
- Why: Beginners need to learn without GCP credentials or Terraform setup. Veterans need production deployment.
- How: `BANKOPS_USE_MOCK_DATA=1` and `BANKOPS_ENABLE_VERTEX_REASONING=0` (defaults) enable deterministic mock mode.
- Files: `tools/log_tool.py` and `tools/runbook_tool.py` detect mode and return mock data or BigQuery results.
- Learning benefit: The same code runs locally AND remotely; no separate implementations.

**3. Knowledge as Embedded Vectors (RAG)**
- Why: Runbooks and security policies are natural language; vector search finds semantically similar guidance without hardcoding SQL in agents.
- Tech: `ML.GENERATE_EMBEDDING` with Gemini embedding model + `ML.DISTANCE(COSINE)` in BigQuery.
- Knowledge files: `knowledge/system_incidents.md` and `knowledge/security_policies.md` → loaded by `scripts/load_knowledge.py`.
- Agent perspective: Tool call `get_remediation_steps("Connection Reset")` returns the closest matching knowledge, not raw SQL.

**4. MCP-Style Tool Declarations**
- Why: Agents must not hardcode business logic (SQL, API calls). They declare interfaces and let tools execute.
- Declaration: `FunctionDeclaration` in `get_tool_definitions()` defines parameter schema.
- Execution: Local mode executes Python functions directly; cloud mode uses Vertex AI's tool calling.
- Benefit: Agents focus on reasoning; infrastructure specialists own the implementation.

**5. No Hardcoded Credentials or Secrets**
- Config source: `config.py` reads from environment variables with safe defaults.
- Terraform outputs: GCS bucket, BigQuery dataset, model names all parametrized.
- Cloud deployment: `scripts/deploy_analyst.py` uses `requirements.txt` + `extra_packages` to package agents as managed resources.

---

## Runtime Modes

### Local Learning Mode (Default)
```bash
BANKOPS_USE_MOCK_DATA=1 BANKOPS_ENABLE_VERTEX_REASONING=0 python3 main.py
```
- Logs: Return from `_MOCK_LOG_WINDOWS` dict in `tools/log_tool.py`.
- Knowledge: Loaded from `knowledge/*.md` file system.
- Models: Not initialized; agents skip model setup.
- Use case: Understand control flow, test locally, teach beginners.

### Cloud Mode
```bash
BANKOPS_USE_MOCK_DATA=0 BANKOPS_ENABLE_VERTEX_REASONING=1 python3 main.py
```
- Logs: BigQuery `raw_logs` table (parameterized query with incident timestamp).
- Knowledge: BigQuery vector search with embedding model.
- Models: `GenerativeModel` initialized with Vertex AI (gemini-1.5-flash for workers, gemini-1.5-pro for supervisor).
- Prerequisites: Terraform provisioned, knowledge loaded, GCP credentials available.

---

## File-by-File Patterns

### Configuration Layer
- **`config.py`**: Frozen dataclass `BankOpsSettings` with `project_id`, `location`, `dataset_id`, model names, mock/reasoning flags.
  - Properties compute fully-qualified names: `raw_logs_table_fqn`, `knowledge_table_fqn`, `embedding_model_fqn`.
  - Source: Environment variables with banking-safe defaults (UTC, europe-west1, log_anomaly_data).

### Agent Layer (`agents/*.py`)
All agents follow the **Blueprint Lifecycle**: `__init__` → `set_up()` → `query()`.

- **`supervisor.py`**: `BankOpsSupervisor` class.
  - `get_tool_definitions()`: Two tool schemas: `call_incident_analyst`, `call_security_analyst`.
  - `_route_incident()`: Keyword-based static router (legacy workaround until remote tool calling is available).
  - `query()`: Calls specialist wrapper and formats output.
  - Note: Supervisor declares tools but doesn't execute Vertex AI calls in local mode; it delegates via Python function calls.

- **`incident_analyst.py`**: `IncidentAnalyst` class + `call_incident_analyst()` wrapper.
  - `get_tool_definitions()`: Two tool schemas: `fetch_recent_logs`, `get_remediation_steps`.
  - Workflow (encoded in `get_system_instruction()`): **Fetch logs → Extract fault → Retrieve runbook → Synthesize fix**.
  - Fault extraction: `_identify_primary_fault()` regex-searches for patterns like "Connection Reset", "Timeout", "cache".
  - Least privilege: Only references `tools.log_tool` and `tools.runbook_tool` (system domain).

- **`security_analyst.py`**: `SecurityAnalyst` class + `call_security_analyst()` wrapper.
  - `get_tool_definitions()`: Same tool names but different doc_category filters.
  - Workflow: **Fetch logs → Extract security signal → Retrieve policy → Synthesize risk report**.
  - Signal extraction: `_identify_security_signal()` matches "Unauthorized", "credential stuffing", "401", etc.
  - Least privilege: Same tool names, different knowledge doc_category ("SECURITY" vs. "SYSTEM").

- **`actor.py`**: `BankOpsActor` class (dry-run action layer).
  - `query()`: Parses action requests and calls `create_incident_ticket()` or `notify_security_lead()`.
  - Purpose: Separate analysis from actuation for auditability and testing.

### Tool Layer (`tools/*.py`)

- **`log_tool.py`**: `fetch_recent_logs(timestamp)`.
  - Mock mode: Returns deterministic `_MOCK_LOG_WINDOWS` keyed by timestamp prefix.
  - Cloud mode: Parameterized BigQuery query with timestamp and limit.
  - Design: Agents call this via `FunctionDeclaration`; they don't know whether it's mock or cloud.

- **`runbook_tool.py`**: `search_knowledge_base(search_query, doc_category)`.
  - Subfunctions: `get_remediation_steps()` (SYSTEM), `get_security_guidance()` (SECURITY).
  - Mock mode: Reads `knowledge/*.md` files; keyword-match to decide if content applies.
  - Cloud mode: BigQuery vector search with cosine distance to embedding model.
  - Design: Single function, filtered by doc_category and search intent.

- **`actions.py`**: `create_incident_ticket()`, `notify_security_lead()`.
  - Dry-run implementations: Return formatted strings (no real ticket system).
  - Learning purpose: Show how analysis output would trigger downstream actions.

### Knowledge Layer (`knowledge/*.md`)
- **`system_incidents.md`**: Runbook for infrastructure faults (Connection Reset, Timeout, Cache).
- **`security_policies.md`**: Policy for authentication anomalies (Unauthorized, credential stuffing).
- Design: Human-language natural language; agents search these via vector embeddings, not SQL LIKE.

### Deployment Layer (`scripts/*.py`)

- **`load_knowledge.py`**: One-time script to embed and load knowledge into BigQuery.
  - Clears existing `agent_knowledge_base` table.
  - Reads `knowledge/*.md`, generates embeddings via Gemini embedding model, inserts rows.
  - Must run after Terraform provisioning and before first cloud-mode agent run.

- **`deploy_analyst.py`**: Packages `IncidentAnalyst` class into Vertex AI Reasoning Engine.
  - Calls `reasoning_engines.ReasoningEngine.create(analyst_instance, ...)`.
  - Includes `requirements.txt` and `extra_packages` (agents/, tools/, config.py).
  - Saves resource name to `agents/incident_analyst_resource_id.txt`.

- **`deploy_agents.py`**: Packages all three agents (Supervisor, IncidentAnalyst, SecurityAnalyst).
  - Helper `_deploy_engine()`: Wraps the ReasoningEngine.create() call.
  - Output: `agents/reasoning_engine_resources.json` with resource names for later invocation.

### Infrastructure Layer (`terraform/main.tf`)

- **Dataset**: `google_bigquery_dataset.aiops_dataset` in `europe-west1`.
- **Connection**: `google_bigquery_connection.ai_connection` for BigQuery ↔ Vertex AI bridge.
- **IAM**: `google_project_iam_member.connection_ai_user` grants AI Platform User role to connection service account.
- **Knowledge Table**: `google_bigquery_table.agent_knowledge_base` (doc_category, content, embedding).
- **Embedding Model**: `google_bigquery_routine.create_embedding_model` stored procedure to create remote model.
- **Staging Bucket**: `google_storage_bucket.agent_staging` for packaging agents.
- **Propagation Delay**: `time_sleep.wait_30_seconds` ensures IAM propagates before model init.

### Testing Layer (`tests/test_bankops_flow.py`)

- Unit tests for each tool, specialist, and supervisor in local mock mode.
- No GCP dependencies; all assertions work offline.
- Examples: Log fetch returns mock data, runbook search returns knowledge, supervisor routes correctly.

### Entrypoint (`main.py`)

- Creates two sample incidents: log volume spike (infrastructure) and 401 spike (security).
- Calls `BankOpsSupervisor.resolve()` for each.
- Prints formatted reports.

---

## Critical Developer Workflows

### 1. Local Development (No GCP)
```bash
# Install dependencies
python3 -m pip install -r requirements.txt

# Run mock demo
BANKOPS_USE_MOCK_DATA=1 BANKOPS_ENABLE_VERTEX_REASONING=0 python3 main.py

# Run tests
python3 -m unittest discover -s tests
```

### 2. Knowledge Update
Edit `knowledge/system_incidents.md` or `knowledge/security_policies.md`, then (in cloud mode):
```bash
python3 scripts/load_knowledge.py
```
This clears and re-embeds the knowledge table. Local mock mode always reads from disk files.

### 3. Infrastructure Provisioning
```bash
# Set project ID
export BANKOPS_PROJECT_ID=my-gcp-project

# Plan and apply Terraform
cd terraform
terraform init
terraform plan -var="project_id=$BANKOPS_PROJECT_ID"
terraform apply -var="project_id=$BANKOPS_PROJECT_ID"

# Verify: Check BigQuery dataset and GCS bucket
gcloud bigquery datasets list --project=$BANKOPS_PROJECT_ID
gsutil ls gs://$BANKOPS_PROJECT_ID-agent-staging
```

### 4. Deploy to Vertex AI
```bash
# After Terraform and knowledge load
python3 scripts/deploy_analyst.py  # Deploy one specialist
# or
python3 scripts/deploy_agents.py  # Deploy supervisor + all specialists

# Monitor: Check Vertex AI Reasoning Engines in GCP console
# Or: cat agents/reasoning_engine_resources.json
```

### 5. Update an Agent's System Instructions
Edit `get_system_instruction()` in the agent class, then redeploy:
```bash
python3 scripts/deploy_agents.py  # Repackages with new instructions
```

---

## Common Extension Points

### Adding a New Specialist
1. Create `agents/new_analyst.py` mirroring `IncidentAnalyst` or `SecurityAnalyst`.
2. Implement `__init__`, `get_tool_definitions()`, `get_tools()`, `get_system_instruction()`, `set_up()`, `query()`.
3. Add tool functions to `tools/` as needed.
4. Update `agents/supervisor.py` to recognize the new domain and route to it.
5. Add knowledge docs to `knowledge/` with a new category (update `load_knowledge.py`).
6. Add unit tests to `tests/test_bankops_flow.py`.

### Adding a New Tool
1. Create a function in `tools/new_tool.py`.
2. Add `FunctionDeclaration` to relevant agent's `get_tool_definitions()`.
3. In cloud mode, Vertex AI will invoke the tool; in mock mode, the tool runs locally.

### Changing the Embedding Model
Update `config.py` `embedding_model` default and `terraform/main.tf` endpoint. Redeploy Terraform and reload knowledge.

### Changing the Region
Update `config.py` `location` and `terraform/main.tf` `region`. Ensure the region supports Gemini models.

---

## Key Learning Objectives This Project Teaches

1. **Multi-agent routing**: How to split a monolithic problem into specialist agents.
2. **Blueprint lifecycle**: `__init__` (config), `set_up()` (initialization), `query()` (reasoning).
3. **MCP-style tools**: Declaring tool interfaces vs. implementations.
4. **Dual-mode systems**: Local mocks + cloud execution in the same codebase.
5. **RAG (Retrieval-Augmented Generation)**: Using vector embeddings for semantic knowledge lookup.
6. **Infrastructure as Code**: Terraform resources as the source of truth, not console clicks.
7. **Least privilege**: Domain-specific tool access and knowledge filtering.
8. **Banking compliance**: UTC timestamps, sovereign regions, audit trails via dry-run actions.

