# Design Decisions: BankOps Investigator Architecture

This document explains the "WHY" behind each architectural decision, helping you understand the reasoning that connects everything together.

---

## 1. The Supervisor-Worker Pattern (Multi-Agent, Not Monolithic)

### The Problem
Banking incidents are **heterogeneous**:
- **Infrastructure incidents** (log spikes, timeouts, connection errors) → need operational runbooks, focus on MTTR
- **Security incidents** (401 spikes, credential attacks, unauthorized access) → need policy compliance, focus on containment

A single monolithic agent mixing both concerns would:
- Violate least-privilege (agent sees ALL tools and knowledge)
- Increase hallucination risk (agent confused by mixed domain context)
- Fail compliance audits (no clear separation of concerns)

### Our Solution
**Supervisor-Worker Pattern** (`agents/supervisor.py` → `IncidentAnalyst` or `SecurityAnalyst`):

1. **Supervisor** inspects incident keywords (e.g., "401", "Unauthorized", "credential").
2. **Routes to specialist**: Infrastructure issues → IncidentAnalyst; Security issues → SecurityAnalyst.
3. **Each specialist has domain-specific**: tools, knowledge base categories, system instructions.

### Learning Benefit
You see how to **decompose a monolithic problem** into isolated expert domains, a critical pattern in enterprise AI systems.

---

## 2. The Blueprint Lifecycle: `__init__` → `set_up()` → `query()`

### The Problem
Agents need to:
- Accept configuration (project_id, location).
- Initialize cloud resources lazily (don't connect to Vertex AI until needed).
- Provide a single entry point for reasoning.

### Our Solution
Every agent follows the **Blueprint lifecycle**:

```python
class IncidentAnalyst:
    def __init__(self, project_id=None, location=None):
        # Capture static config; don't initialize anything yet
        self.project_id = project_id or settings.project_id
        self.location = location or settings.location
        self._is_ready = False
    
    def set_up(self):
        # Lazy initialization: only run if not already done
        if self._is_ready:
            return self
        
        if self.settings.enable_vertex_reasoning:
            vertexai.init(...)  # Initialize Vertex AI
            self.model = GenerativeModel(...)  # Create model
        
        self._is_ready = True
        return self
    
    def query(self, input_text: str) -> str:
        # The public API: always call set_up() first to ensure readiness
        self.set_up()
        # ... perform reasoning
        return result
```

### Why This Structure?

1. **Testability**: You can mock `set_up()` by setting `_is_ready = True` without cloud credentials.
2. **Deployability**: When deployed to Reasoning Engine, the cloud container calls `set_up()` once; subsequent queries reuse initialization.
3. **Dual-mode compatibility**: Local mock mode skips model initialization; cloud mode initializes it.

### Learning Benefit
This lifecycle pattern is foundational for **Vertex AI Reasoning Engine deployments** and scales to production multi-agent systems.

---

## 3. Dual Runtime Modes: Local Mock + Cloud

### The Problem
You want to:
- **Learn locally** without GCP setup, credentials, or Terraform.
- **Deploy to production** using Vertex AI and BigQuery.
- **Use the same code** for both paths.

This is **hard** because:
- BigQuery queries need project IDs, dataset names, authentication.
- Gemini models need API keys and proper initialization.
- Local development shouldn't require cloud infrastructure.

### Our Solution
**Conditional Tool Behavior** (environment variables + try/except):

```python
# tools/log_tool.py
settings = get_settings()
if settings.use_mock_data or bigquery is None:
    return _get_mock_logs(timestamp)  # Return from _MOCK_LOG_WINDOWS dict
else:
    client = bigquery.Client(project=settings.project_id)
    # Query BigQuery
```

**In config.py**:
```python
use_mock_data: bool = _env_flag("BANKOPS_USE_MOCK_DATA", True)  # Default True
enable_vertex_reasoning: bool = _env_flag("BANKOPS_ENABLE_VERTEX_REASONING", False)
```

**In agents**:
```python
def set_up(self):
    if self._is_ready:
        return self
    
    if self.settings.enable_vertex_reasoning:  # Only initialize if cloud mode
        vertexai.init(...)
        self.model = GenerativeModel(...)
    
    self._is_ready = True
    return self
```

### How It Works

| Mode | BANKOPS_USE_MOCK_DATA | BANKOPS_ENABLE_VERTEX_REASONING | Behavior |
|------|---|---|---|
| Local Learning | 1 | 0 | Mock logs, mock knowledge, no model initialization |
| Cloud | 0 | 1 | Real BigQuery queries, real Vertex AI models |

### Why This Matters

**For Learning**:
```bash
python3 main.py  # Works offline, deterministic output
python3 -m unittest discover -s tests  # No GCP credentials needed
```

**For Production**:
```bash
export BANKOPS_PROJECT_ID=my-gcp-project
export BANKOPS_USE_MOCK_DATA=0
export BANKOPS_ENABLE_VERTEX_REASONING=1
python3 main.py  # Uses real cloud resources
```

### Learning Benefit
You understand how to build **enterprise ML systems that work both locally and in the cloud** without code duplication.

---

## 4. Knowledge as Vectors (RAG Pattern)

### The Problem
Runbooks and security policies are **natural language**:
- `knowledge/system_incidents.md`: "When you see 'Connection Reset', perform a graceful restart."
- `knowledge/security_policies.md`: "If 'Unauthorized' pattern detected, notify security lead."

Agents need to **find the right guidance** given an error string, but exact SQL LIKE matching is too brittle.

### Our Solution
**BigQuery Vector Search with Semantic Embeddings**:

1. **Embedding model**: Gemini embedding-001 (remote model in BigQuery).
2. **Vector storage**: `agent_knowledge_base` table with schema:
   - `doc_category` (STRING): "SYSTEM" or "SECURITY"
   - `content` (STRING): Full runbook text
   - `embedding` (FLOAT64 ARRAY): Generated via `ML.GENERATE_EMBEDDING`

3. **Search query**:
   ```sql
   SELECT content
   FROM agent_knowledge_base
   WHERE doc_category = "SYSTEM"
   ORDER BY ML.DISTANCE(embedding, QUERY_EMBEDDING, 'COSINE') ASC
   LIMIT 1
   ```

4. **From agent perspective**:
   ```python
   runbook = get_remediation_steps("Connection Reset")  # Returns best-match runbook
   ```

### Why Not Simple String Search?

| Approach | Pros | Cons |
|----------|------|------|
| SQL LIKE | Simple, fast | Brittle; requires exact keywords |
| Vector Search | Semantic; finds related guidance | Slower, requires embedding model |

Vector search enables agents to find guidance even with **paraphrased or slightly different** error descriptions.

### Loading Knowledge

In `scripts/load_knowledge.py`:
```python
# Read knowledge files
content = file_path.read_text()

# Generate embeddings using Gemini model
insert_sql = f"""
    INSERT INTO {settings.knowledge_table_fqn}
    SELECT
        @doc_category AS doc_category,
        content,
        ml_generate_embedding_result AS embedding
    FROM ML.GENERATE_EMBEDDING(
        MODEL {settings.embedding_model_fqn},
        (SELECT @content AS content),
        STRUCT('RETRIEVAL_DOCUMENT' AS task_type)
    )
"""
```

**One-time setup** (after Terraform provisioning):
```bash
python3 scripts/load_knowledge.py
```

### Learning Benefit
You learn **RAG (Retrieval-Augmented Generation)** at the BigQuery level—a critical pattern for LLM applications that need grounding in enterprise data.

---

## 5. MCP-Style Tool Declarations

### The Problem
Agents should **not hardcode business logic**:
- SQL queries
- API calls
- Data transformations

This violates separation of concerns and makes code hard to test, audit, and deploy.

### Our Solution
**Interface-First Tool Design** using Vertex AI's `FunctionDeclaration`:

1. **Agent declares tool interface** (schema):
   ```python
   FunctionDeclaration(
       name="fetch_recent_logs",
       description="Fetch recent logs around the incident timestamp",
       parameters={
           "type": "object",
           "properties": {
               "incident_timestamp": {
                   "type": "string",
                   "description": "UTC timestamp"
               }
           },
           "required": ["incident_timestamp"],
       }
   )
   ```

2. **Tool lives separately** (`tools/log_tool.py`):
   ```python
   def fetch_recent_logs(timestamp: str, limit: int = 10) -> str:
       settings = get_settings()
       if settings.use_mock_data or bigquery is None:
           return _get_mock_logs(timestamp)  # Mock
       else:
           # Real BigQuery query
           ...
   ```

3. **At runtime**:
   - **Local mode**: Agent calls Python function directly.
   - **Cloud mode**: Vertex AI calls the function on the agent's behalf.

### Why This Matters

| Without MCP | With MCP |
|---|---|
| Agent hardcodes SQL → hard to reuse, hard to audit | Tool defines SQL → reusable, auditable |
| Agent calls BigQuery directly → can't work offline | Tool layer abstracts mock/cloud → works both ways |
| Agent logic mixed with data access → hard to test | Agent logic separate from tools → easy to test |

### Learning Benefit
You understand **Model Context Protocol (MCP)** principles—how to decouple agent reasoning from tool implementation, a critical pattern for production AI systems.

---

## 6. Infrastructure as Code (Terraform)

### The Problem
Cloud resources can be created via:
- GCP Console (clickops) → manual, undocumented, irreproducible
- Terraform → version-controlled, auditable, repeatable

Banking systems require **compliance**: every change must be traceable.

### Our Solution
**`terraform/main.tf`** defines all cloud resources:

1. **BigQuery Dataset** (`log_anomaly_data`):
   - Region: `europe-west1` (banking compliance, model availability)
   - Delete protection: `delete_contents_on_destroy = true` (safety)

2. **BigQuery Connection** (bridge for AI model):
   ```hcl
   resource "google_bigquery_connection" "ai_connection" {
       connection_id = "ai-bridge"
       location      = "europe-west1"
       cloud_resource {}  # Creates service account
   }
   ```

3. **IAM Permissions** (BigQuery connection service account can call Vertex AI):
   ```hcl
   resource "google_project_iam_member" "connection_ai_user" {
       role   = "roles/aiplatform.user"
       member = "serviceAccount:${google_bigquery_connection.ai_connection.cloud_resource[0].service_account_id}"
   }
   ```

4. **Embedding Model** (remote model via connection):
   ```hcl
   resource "google_bigquery_routine" "create_embedding_model" {
       routine_type    = "PROCEDURE"
       definition_body = """
           CREATE OR REPLACE MODEL `log_anomaly_data.embedding_model`
           REMOTE WITH CONNECTION `europe-west1.ai-bridge`
           OPTIONS (ENDPOINT = 'gemini-embedding-001');
       """
   }
   ```

5. **Staging Bucket** (for agent deployment):
   ```hcl
   resource "google_storage_bucket" "agent_staging" {
       name     = "${var.project_id}-agent-staging"
       location = "europe-west1"
   }
   ```

### Deployment Workflow
```bash
# 1. Set project
export BANKOPS_PROJECT_ID=my-project

# 2. Initialize Terraform
cd terraform
terraform init

# 3. Plan (review what will be created)
terraform plan -var="project_id=$BANKOPS_PROJECT_ID"

# 4. Apply (create resources)
terraform apply -var="project_id=$BANKOPS_PROJECT_ID"

# 5. Verify resources exist
gcloud bigquery datasets list --project=$BANKOPS_PROJECT_ID
gsutil ls gs://$BANKOPS_PROJECT_ID-agent-staging
```

### Why Terraform?
1. **Auditable**: Every resource change is in version control.
2. **Repeatable**: You can destroy and recreate identical infrastructure.
3. **Testable**: You can run `terraform plan` before applying.
4. **Scalable**: Easy to add new regions, projects, or resources.

### Learning Benefit
You understand **Infrastructure as Code** as a pillar of enterprise software engineering, especially for regulated industries.

---

## 7. Least Privilege: Domain-Specific Tool Access

### The Problem
If every agent has access to all tools, they could:
- Security agent accidentally accessing operational runbooks (confusion).
- Incident analyst accessing security policies (scope creep).

### Our Solution
**Agents declare only domain-relevant tools**:

**IncidentAnalyst** (`agents/incident_analyst.py`):
```python
def get_tool_definitions(self):
    return [
        FunctionDeclaration(name="fetch_recent_logs", ...),
        FunctionDeclaration(name="get_remediation_steps", ...),  # SYSTEM domain
    ]
```

**SecurityAnalyst** (`agents/security_analyst.py`):
```python
def get_tool_definitions(self):
    return [
        FunctionDeclaration(name="fetch_recent_logs", ...),
        FunctionDeclaration(name="get_security_guidance", ...),  # SECURITY domain
    ]
```

**Knowledge filtering** in `tools/runbook_tool.py`:
```python
def search_knowledge_base(search_query: str, doc_category: str) -> str:
    # Only returns content where doc_category matches
    # IncidentAnalyst can only search SYSTEM category
    # SecurityAnalyst can only search SECURITY category
```

### Why This Matters
1. **Compliance**: Audit trail shows which analyst accessed which data.
2. **Isolation**: If one agent is compromised, damage is limited.
3. **Correctness**: Each agent focuses on its domain, reducing hallucination.

### Learning Benefit
You understand **zero-trust architecture** and principle of least privilege in AI systems.

---

## 8. UTC and Sovereign Regions (Banking Compliance)

### The Problem
Banking incidents happen across time zones. Without **UTC normalization**:
- Timestamps are ambiguous: is "3 PM" US Eastern or European?
- Incident timelines become unreliable.
- Compliance audits fail.

### Our Solution
**Enforce UTC everywhere**:

In `config.py`:
```python
timezone: str = "UTC"  # Hardcoded, immutable
```

In agents' system instructions:
```python
f"- Always operate in {self.settings.timezone}.",
```

In actions (`tools/actions.py`):
```python
from datetime import datetime, timezone
created_at = datetime.now(timezone.utc).isoformat()  # Always UTC
```

**Region consistency** (`europe-west1`):
- `config.py`: `location = "europe-west1"`
- `terraform/main.tf`: `region = "europe-west1"`
- Rationale: EU regulatory compliance (GDPR), model availability for Gemini.

### Why This Matters
1. **Compliance**: Banking regulators require precise, unambiguous timestamps.
2. **Operations**: SOC (Security Operations Center) teams in multiple regions can coordinate.
3. **Data sovereignty**: EU-based infrastructure for EU banking operations.

### Learning Benefit
You understand **regulatory requirements** in enterprise AI systems, especially for financial services.

---

## 9. Vertex AI Reasoning Engine Deployment

### The Problem
You want to deploy agents to **managed cloud infrastructure**, not manage servers yourself.

### Our Solution
**Vertex AI Reasoning Engine** (managed, serverless):

In `scripts/deploy_analyst.py`:
```python
from vertexai.preview import reasoning_engines

analyst_instance = IncidentAnalyst(project_id, location)

remote_agent = reasoning_engines.ReasoningEngine.create(
    analyst_instance,
    display_name="BankOps-Incident-Analyst",
    requirements=str(ROOT_DIR / "requirements.txt"),
    extra_packages=[
        str(ROOT_DIR / "agents"),
        str(ROOT_DIR / "tools"),
        str(ROOT_DIR / "config.py"),
    ],
)
```

### What Happens
1. SDK packages your agent class + dependencies.
2. Uploads to GCS staging bucket.
3. Creates managed container on Vertex AI.
4. Container runs `set_up()` on initialization.
5. `query()` becomes the serverless API endpoint.

### Why This Approach
1. **No VM management**: You don't manage infrastructure.
2. **Auto-scaling**: Handled by Google.
3. **Stateless**: Each query gets a fresh container.
4. **Integrated**: BigQuery, Vertex AI, GCS all co-located.

### Learning Benefit
You understand **serverless AI deployment** on Google Cloud, a production-grade pattern.

---

## 10. Why This Project Is a Learning Tool

Every decision here teaches an enterprise AI principle:

| Decision | Teaches |
|----------|---------|
| Supervisor-worker pattern | Multi-agent decomposition |
| Blueprint lifecycle | Managed resource patterns |
| Dual-mode runtime | Local dev + cloud production |
| RAG vectors | Enterprise knowledge grounding |
| MCP-style tools | Tool abstraction and modularity |
| Terraform | Infrastructure as code |
| Least privilege | Security and compliance |
| UTC + sovereign regions | Regulatory compliance |
| Reasoning Engine | Serverless AI deployment |

Together, they form a **production-ready template** for enterprise AIOps systems.


