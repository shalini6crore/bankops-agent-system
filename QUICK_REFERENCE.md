# Quick Reference: BankOps Architecture at a Glance

A visual and textual reference guide for understanding the entire system quickly.

---

## System Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                        BankOps Investigator                         │
│                    Incident Investigation System                    │
└─────────────────────────────────────────────────────────────────────┘

                              INPUT
                                ↓
                    ┌─────────────────────┐
                    │  Raw Incident JSON  │
                    │ {timestamp, anomaly,│
                    │   details}          │
                    └─────────────────────┘
                                ↓
                    ┌─────────────────────────────────────┐
                    │  BankOpsSupervisor (Dispatcher)     │
                    │  Rules: "401" → SECURITY            │
                    │         "timeout" → INFRASTRUCTURE  │
                    └─────────────────────────────────────┘
                            ↙          ↖
        ┌─────────────────────────┐  ┌──────────────────────────┐
        │ Infrastructure Path     │  │ Security Path            │
        │                         │  │                          │
        │ IncidentAnalyst         │  │ SecurityAnalyst          │
        │ ├─ Fetch Logs          │  │ ├─ Fetch Logs           │
        │ ├─ Extract Fault       │  │ ├─ Extract Signal       │
        │ │  (regex match)       │  │ │  (regex match)        │
        │ ├─ Get Remediation     │  │ ├─ Get Policy           │
        │ │  (vector search)     │  │ │  (vector search)      │
        │ └─ Synthesize Report   │  │ └─ Synthesize Report    │
        │                         │  │                          │
        │ Tools:                  │  │ Tools:                   │
        │ • fetch_recent_logs    │  │ • fetch_recent_logs     │
        │ • get_remediation_     │  │ • get_security_         │
        │   steps                │  │   guidance              │
        │                         │  │                          │
        │ Knowledge:             │  │ Knowledge:              │
        │ • system_incidents.md  │  │ • security_policies.md  │
        │ • doc_category: SYSTEM │  │ • doc_category: SECURITY│
        └─────────────────────────┘  └──────────────────────────┘
                        ↓                        ↓
              ┌──────────────────┐    ┌──────────────────────┐
              │ "Connection Reset"│    │"Unauthorized Access" │
              │ Root Cause Report │    │ Risk Assessment      │
              │ + Remediation     │    │ + Approved Action    │
              └──────────────────┘    └──────────────────────┘
                                ↓
                    ┌─────────────────────┐
                    │ Supervisor Formats  │
                    │ and Returns Output  │
                    └─────────────────────┘
                                ↓
                            OUTPUT
```

---

## Data Stores (Dual Mode)

```
┌────────────────────────────────────────────────────────────────────┐
│                          LOCAL MODE                                │
│  (BANKOPS_USE_MOCK_DATA=1, BANKOPS_ENABLE_VERTEX_REASONING=0)     │
├────────────────────────────────────────────────────────────────────��
│                                                                    │
│  Logs:                      Knowledge:                             │
│  ┌─────────────────────┐   ┌─────────────────────┐                │
│  │ _MOCK_LOG_WINDOWS   │   │ knowledge/          │                │
│  │ dict in Python      │   │ system_incidents.md │                │
│  │ {timestamp: [       │   │ security_policies.md│                │
│  │   logs...           │   │                     │                │
│  │ ]}                  │   │ Loaded via          │                │
│  └─────────────────────┘   │ read_text()         │                │
│                             └─────────────────────┘                │
│                                                                    │
└────────────────────────────────────────────���───────────────────────┘

┌────────────────────────────────────────────────────────────────────┐
│                          CLOUD MODE                                │
│  (BANKOPS_USE_MOCK_DATA=0, BANKOPS_ENABLE_VERTEX_REASONING=1)     │
├────────────────────────────────────────────────────────────────────┤
│                                                                    │
│  BigQuery Dataset: log_anomaly_data (europe-west1)               │
│  ┌────────────────────────────────────────────────────────────┐  │
│  │ Tables:                                                     │  │
│  │ ├─ raw_logs                (schema: timestamp, level,      │  │
│  │ │                           content)                       │  │
│  │ │                           Query: parameterized SQL       │  │
│  │ │                                                          │  │
│  │ ├─ agent_knowledge_base    (schema: doc_category,         │  │
│  │ │                           content, embedding)            │  │
│  │ │                           Vector Search: cosine distance │  │
│  │ │                                                          │  │
│  │ └─ embedding_model         Remote model (Gemini)          │  │
│  │                            via ai-bridge connection       │  │
│  │                                                            │  │
│  │ Connection:                                                │  │
│  │ google_bigquery_connection.ai_connection                  │  │
│  │ (service account for BigQuery↔Vertex AI)                  │  │
│  └──────────��─────────────────────────────────────────────────┘  │
│                                                                    │
└────────────────────────────────────────────────────────────────────┘
```

---

## The Blueprint Lifecycle

```
Every Agent Follows This Pattern:

┌─────────────────────────────────────────────────────────┐
│  PHASE 1: __init__(project_id, location)              │
│  • Capture config parameters                           │
│  • Store settings object                               │
│  • Initialize _is_ready = False                        │
│  • NO cloud resource initialization yet               │
└─────────────────────────────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────┐
│  PHASE 2: set_up()                                     │
│  • Check if already ready (idempotent)                │
│  • If enable_vertex_reasoning:                        │
│    - vertexai.init(project, location)                │
│    - Create GenerativeModel with tools               │
│    - Attach system instructions                       │
│  • Set _is_ready = True                              │
│  • Return self (for chaining)                         │
└─────────────────────────────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────┐
│  PHASE 3: query(input_text) → result                   │
│  • Call self.set_up() (ensures ready)                 │
│  • Parse input                                        │
│  • Execute reasoning (fetch, analyze, retrieve)      │
│  • Return formatted output                           │
└─────────────────────────────────────────────────────────┘

Why This Structure?
├─ Testability: Can test without cloud initialization
├─ Deployability: set_up() runs once in container
├─ Dual-mode: Skips model init in mock mode
└─ Scalability: Ready for Vertex AI engines
```

---

## Tool Declaration vs. Implementation

```
AGENT SIDE (Interface Declaration):

def get_tool_definitions(self):
    return [
        FunctionDeclaration(
            name="fetch_recent_logs",
            description="Fetch logs from incident timestamp",
            parameters={
                "type": "object",
                "properties": {
                    "incident_timestamp": {"type": "string"}
                },
                "required": ["incident_timestamp"]
            }
        ),
        FunctionDeclaration(
            name="get_remediation_steps",
            description="Retrieve infrastructure runbook",
            parameters={...}
        )
    ]

TOOL SIDE (Implementation):

# tools/log_tool.py
def fetch_recent_logs(timestamp: str) -> str:
    settings = get_settings()
    if settings.use_mock_data or bigquery is None:
        return _get_mock_logs(timestamp)  # Mock
    else:
        # Cloud: parameterized BigQuery query
        client = bigquery.Client(project=settings.project_id)
        sql = f"SELECT ... FROM {settings.raw_logs_table_fqn} WHERE ..."
        return client.query(sql, job_config=query_config).result()

# tools/runbook_tool.py
def get_remediation_steps(error_message: str) -> str:
    # Delegates to search_knowledge_base with doc_category="SYSTEM"
    return search_knowledge_base(search_query=error_message, doc_category="SYSTEM")

EXECUTION:
┌─ Local Mode:
│  Agent calls Python function directly
│  fetch_recent_logs(timestamp) → _get_mock_logs()
│
└─ Cloud Mode:
   Vertex AI calls function via tool calling
   fetch_recent_logs(timestamp) → BigQuery query
```

---

## Routing Logic (Keyword-Based)

```
supervisor._route_incident(raw_incident_json):

SECURITY_KEYWORDS = [
    "unauthorized",
    "credential",
    "attack",
    "security",
    "authentication",
    "401"
]

INPUT: {"timestamp": "...", "anomaly": "401 error spike", ...}

LOGIC:
1. lowered = raw_incident_json.lower()
2. if any(keyword in lowered for keyword in SECURITY_KEYWORDS):
       return "security"
   else:
       return "incident"

RESULT: "security" → route to SecurityAnalyst

OUTPUT:
- "security" → call_security_analyst()
- "incident" → call_incident_analyst()
```

---

## Knowledge Retrieval Flow

```
LOCAL MODE (Keyword Matching):

Query: "Connection Reset"
  ↓
Load: knowledge/system_incidents.md (full text)
  ↓
Check: Does "Connection Reset" match keywords in ["connection reset", "timeout", "cache"]?
  ↓
Result: Yes → Return full runbook text


CLOUD MODE (Vector Search):

Query: "Connection Reset"
  ↓
Step 1: Generate Embedding
  Query_embedding = Gemini.embed("Connection Reset")
  ↓
Step 2: BigQuery Vector Search
  SELECT content
  FROM agent_knowledge_base
  WHERE doc_category = 'SYSTEM'
  ORDER BY ML.DISTANCE(embedding, Query_embedding, 'COSINE') ASC
  LIMIT 1
  ↓
Step 3: Return Content
  → Runbook for Connection Reset (best semantic match)
```

---

## Least Privilege: Tool Filtering

```
IncidentAnalyst (Infrastructure Domain):

get_tool_definitions() returns:
├─ fetch_recent_logs (general)
└─ get_remediation_steps (SYSTEM only)
    └─ Filters: doc_category = "SYSTEM"

Tools it CAN use:
├─ fetch_recent_logs → Yes
├─ get_remediation_steps → Yes (system runbooks)
└─ get_security_guidance → No (not declared)

Knowledge it SEES:
├─ system_incidents.md → Yes
└─ security_policies.md → No (filtered out)


SecurityAnalyst (Security Domain):

get_tool_definitions() returns:
├─ fetch_recent_logs (general)
└─ get_security_guidance (SECURITY only)
    └─ Filters: doc_category = "SECURITY"

Tools it CAN use:
├─ fetch_recent_logs → Yes
├─ get_remediation_steps → No (not declared)
└─ get_security_guidance → Yes (security policies)

Knowledge it SEES:
├─ system_incidents.md → No (filtered out)
└─ security_policies.md → Yes
```

---

## Configuration Hierarchy

```
DEFAULT HARDCODED (config.py):
├─ project_id: "project-185167ea-45a9-4097-ada"
├─ location: "europe-west1"
├─ dataset_id: "log_anomaly_data"
├─ timezone: "UTC"
├─ use_mock_data: True
└─ enable_vertex_reasoning: False

↓ OVERRIDE WITH ENVIRONMENT VARIABLES:

export BANKOPS_PROJECT_ID=my-gcp-project
export BANKOPS_LOCATION=us-central1
export BANKOPS_USE_MOCK_DATA=0
export BANKOPS_ENABLE_VERTEX_REASONING=1

↓ RESULT:

settings = get_settings()
├─ project_id: "my-gcp-project"
├─ location: "us-central1"
├─ use_mock_data: False
├─ enable_vertex_reasoning: True
└─ (others use defaults)
```

---

## Deployment Flow

```
LOCAL DEVELOPMENT:
                    
python3 main.py ──→ Uses defaults + mock data ──→ Works offline


CLOUD DEPLOYMENT (Phase 1: Infrastructure):

terraform init
  ↓
terraform plan -var="project_id=$PROJECT_ID"
  ↓
terraform apply -var="project_id=$PROJECT_ID"
  ├─ Creates: BigQuery dataset, connection, knowledge table
  ├─ Creates: Embedding model routine
  ├─ Creates: Staging bucket
  └─ Time: ~5-10 minutes


CLOUD DEPLOYMENT (Phase 2: Knowledge):

python3 scripts/load_knowledge.py
  ├─ Reads knowledge/*.md files
  ├─ Generates embeddings (Gemini)
  └─ Inserts into agent_knowledge_base table
  Time: ~1-2 minutes


CLOUD DEPLOYMENT (Phase 3: Agent Deployment):

python3 scripts/deploy_agents.py
  ├─ Packages agents → containers
  ├─ Uploads to GCS staging bucket
  ├─ Creates Vertex AI Reasoning Engines
  └─ Saves resource names to JSON
  Time: ~5-10 minutes per agent


RESULT:

projects/$PROJECT_ID/locations/europe-west1/reasoningEngines/supervisor
projects/$PROJECT_ID/locations/europe-west1/reasoningEngines/incident_analyst
projects/$PROJECT_ID/locations/europe-west1/reasoningEngines/security_analyst

These are now callable managed resources.
```

---

## Quick Command Reference

```bash
# LOCAL DEVELOPMENT

# Install dependencies
python3 -m pip install -r requirements.txt

# Run local demo
python3 main.py

# Run local tests (no GCP needed)
python3 -m unittest discover -s tests

# Run specific test
python3 -m unittest tests.test_bankops_flow.BankOpsFlowTests.test_supervisor_routes_security_case


# CLOUD DEPLOYMENT

# Set up environment
export BANKOPS_PROJECT_ID=my-gcp-project
export BANKOPS_LOCATION=europe-west1

# Create cloud resources
cd terraform
terraform init
terraform plan -var="project_id=$BANKOPS_PROJECT_ID"
terraform apply -var="project_id=$BANKOPS_PROJECT_ID"

# Load knowledge into BigQuery
python3 scripts/load_knowledge.py

# Deploy agents
python3 scripts/deploy_analyst.py          # Single agent
python3 scripts/deploy_agents.py          # All agents

# Check deployment
cat agents/reasoning_engine_resources.json
gcloud beta ai reasoning-engines list --project=$BANKOPS_PROJECT_ID


# CLOUD MODE TESTING

# Disable mock, enable cloud
export BANKOPS_USE_MOCK_DATA=0
export BANKOPS_ENABLE_VERTEX_REASONING=1

# Run tests in cloud mode (requires Terraform completed)
python3 -m unittest discover -s tests

# Run demo in cloud mode
python3 main.py
```

---

## File Size Reference

```
Code Files:
├─ agents/supervisor.py ..................... 121 lines
├─ agents/incident_analyst.py ............... 169 lines
├─ agents/security_analyst.py ............... 161 lines
├─ agents/actor.py .......................... 45 lines
├─ tools/log_tool.py ........................ 71 lines
├─ tools/runbook_tool.py .................... 79 lines
├─ tools/actions.py ......................... 31 lines
├─ config.py ............................... 64 lines
├─ main.py ................................. 29 lines
└─ tests/test_bankops_flow.py ............... 96 lines
   Total Code: ~866 lines

Knowledge Files:
├─ knowledge/system_incidents.md ........... 1 long line (~280 chars)
└─ knowledge/security_policies.md .......... 1 long line (~320 chars)

Infrastructure:
├─ terraform/main.tf ....................... 97 lines
├─ scripts/load_knowledge.py ............... 53 lines
├─ scripts/deploy_analyst.py ............... 47 lines
└─ scripts/deploy_agents.py ................ 70 lines
   Total IaC: ~267 lines

Documentation (NEW):
├─ AGENTS.md ............................... 380+ lines (expanded)
├─ DESIGN_DECISIONS.md ..................... 500+ lines (new)
├─ FILE_BY_FILE.md ......................... 600+ lines (new)
├─ LEARNING_GUIDE.md ....................... 450+ lines (new)
├─ WHAT_WAS_DONE.md ........................ 350+ lines (new)
└─ QUICK_REFERENCE.md (this file) ......... 300+ lines (new)
   Total Documentation: ~2,600 lines
```

---

## Environment Variables Quick Reference

```
BANKOPS_PROJECT_ID
  Default: project-185167ea-45a9-4097-ada
  Usage: export BANKOPS_PROJECT_ID=my-project

BANKOPS_LOCATION
  Default: europe-west1
  Usage: export BANKOPS_LOCATION=europe-west1

BANKOPS_DATASET_ID
  Default: log_anomaly_data
  Usage: (usually don't change)

BANKOPS_RAW_LOGS_TABLE
  Default: raw_logs
  Usage: (usually don't change)

BANKOPS_KNOWLEDGE_TABLE
  Default: agent_knowledge_base
  Usage: (usually don't change)

BANKOPS_EMBEDDING_MODEL
  Default: embedding_model
  Usage: (usually don't change)

BANKOPS_WORKER_MODEL
  Default: gemini-1.5-flash
  Usage: (change if you want different model)

BANKOPS_SUPERVISOR_MODEL
  Default: gemini-1.5-pro
  Usage: (change if you want different model)

BANKOPS_STAGING_BUCKET
  Default: $BANKOPS_PROJECT_ID-agent-staging
  Usage: (usually don't change)

BANKOPS_USE_MOCK_DATA
  Default: 1 (true)
  Usage: export BANKOPS_USE_MOCK_DATA=0  # Use BigQuery

BANKOPS_ENABLE_VERTEX_REASONING
  Default: 0 (false)
  Usage: export BANKOPS_ENABLE_VERTEX_REASONING=1  # Use cloud models
```

---

## Decision Matrix: Local vs. Cloud

| Aspect | Local Mode | Cloud Mode |
|--------|-----------|-----------|
| **Setup** | pip install -r requirements.txt | Terraform + Python scripts |
| **Time to First Run** | ~1 minute | ~20-30 minutes |
| **Prerequisites** | Python 3.10+ | GCP project, credentials, Terraform |
| **Logs Source** | Mock dict in Python | BigQuery parameterized query |
| **Knowledge Source** | Load from .md file system | BigQuery vector search |
| **Models** | None initialized | Vertex AI GenerativeModel |
| **Cost** | $0 | ~$0.10-1.00 (minimal for learning) |
| **Use Case** | Learning, debugging, CI/CD | Production deployment |
| **Determinism** | 100% (same output always) | Depends on model (may vary) |
| **Speed** | Instant (local cache) | ~1-5 seconds (API calls) |
| **Scaling** | N/A (single process) | Auto-scaling via Vertex AI |

---

## Troubleshooting Quick Reference

| Problem | Likely Cause | Solution |
|---------|--------------|----------|
| `ModuleNotFoundError: vertexai` | Missing dependencies | `pip install -r requirements.txt` |
| `FutureWarning: Python 3.9 end of life` | Old Python version | `brew install python@3.11` |
| `No logs found for this window` | Timestamp not in mock data | Use "2008-11-09 21:00:00" or "2008-11-09 21:05:00" |
| `No system guidance matched` | Keyword not in mock | Check spelling (case-sensitive in mock) |
| `Selected Specialist: Incident Analyst` for "401 error" | Routing logic issue | "401" should trigger security route |
| `Cloud mode fails after Terraform` | Knowledge not loaded | Run `python3 scripts/load_knowledge.py` |
| `ReasoningEngine.create() fails` | Staging bucket not found | Terraform needs to complete successfully |
| `BigQuery permission denied` | IAM not propagated | Wait 30+ seconds after Terraform (it does this) |

---

## That's It!

This quick reference covers:
- ✅ System architecture
- ✅ Data flow
- ✅ Lifecycle patterns
- ✅ Tool design
- ✅ Routing logic
- ✅ Knowledge retrieval
- ✅ Security (least privilege)
- ✅ Configuration
- ✅ Deployment
- ✅ Commands
- ✅ Decision matrix
- ✅ Troubleshooting

Use this as a reference while reading the code or the detailed docs.


