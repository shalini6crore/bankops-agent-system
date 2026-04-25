# File-by-File Deep Dive: BankOps Investigator

This document walks through every file in the project with detailed explanations of what's happening, why it's structured that way, and how it connects to the overall architecture.

---

## Core Configuration

### `config.py` — The Single Source of Truth

**Purpose**: Centralize all project settings and provide computed properties for fully-qualified resource names.

**Key Concept**: **Frozen dataclass** (immutable) prevents accidental runtime config changes.

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class BankOpsSettings:
    """Central project settings for local learning and cloud deployment."""
    project_id: str
    location: str
    dataset_id: str
    # ... more fields ...
    use_mock_data: bool
    enable_vertex_reasoning: bool
```

**Why frozen?** In production systems, changing config mid-run is dangerous. Frozen dataclass enforces that config is immutable after creation.

**Environment-based defaults**:
```python
project_id = os.getenv("BANKOPS_PROJECT_ID", "project-185167ea-45a9-4097-ada")
use_mock_data = _env_flag("BANKOPS_USE_MOCK_DATA", True)
```

This pattern allows:
- **Local development**: Use defaults, works offline.
- **Cloud deployment**: Override with environment variables via CI/CD or container runtime.

**Computed properties for fully-qualified names**:
```python
@property
def raw_logs_table_fqn(self) -> str:
    return f"`{self.project_id}.{self.dataset_id}.{self.raw_logs_table}`"
```

Why? BigQuery SQL requires backtick-quoted fully-qualified names: `` `project.dataset.table` ``. Centralizing this prevents typos and inconsistency across the codebase.

**Usage in code**:
```python
# Instead of: SELECT * FROM `my-project.log_anomaly_data.raw_logs`
# We write:
settings = get_settings()
sql = f"SELECT * FROM {settings.raw_logs_table_fqn}"
```

---

## Orchestration & Routing

### `agents/supervisor.py` — The Chief Dispatcher

**Purpose**: Inspect incident characteristics and route to the appropriate specialist.

**Lifecycle**:
```python
class BankOpsSupervisor:
    def __init__(self, project_id=None, location=None):
        # Capture config, don't initialize anything
        settings = get_settings()
        self.project_id = project_id or settings.project_id
        self.location = location or settings.location
        self.model = None
        self._is_ready = False
    
    def set_up(self):
        # Lazy init: only setup once
        if self._is_ready:
            return self
        
        if self.settings.enable_vertex_reasoning:
            vertexai.init(project=self.project_id, location=self.location)
            self.model = GenerativeModel(
                model_name=self.settings.supervisor_model_name,  # gemini-1.5-pro
                tools=self.get_tools(),
                system_instruction=self.get_system_instruction(),
            )
        
        self._is_ready = True
        return self
    
    def query(self, raw_incident_json: str) -> str:
        self.set_up()  # Ensure ready
        # ... routing logic ...
        return formatted_output
```

**Tool Declarations** (MCP pattern):
```python
def get_tool_definitions(self):
    return [
        FunctionDeclaration(
            name="call_incident_analyst",
            description="Delegate infrastructure-focused incidents...",
            parameters={...}
        ),
        FunctionDeclaration(
            name="call_security_analyst",
            description="Delegate access and security incidents...",
            parameters={...}
        ),
    ]
```

In **local mode**, these tools aren't actually called via Vertex AI; instead:

**Routing Logic** (keyword-based):
```python
@staticmethod
def _route_incident(raw_incident_json: str) -> str:
    lowered = raw_incident_json.lower()
    security_keywords = ["unauthorized", "credential", "attack", "401", ...]
    if any(keyword in lowered for keyword in security_keywords):
        return "security"
    return "incident"
```

Then:
```python
def query(self, raw_incident_json: str) -> str:
    route = self._route_incident(raw_incident_json)
    
    if route == "security":
        specialist_report = call_security_analyst(raw_incident_json)
    else:
        specialist_report = call_incident_analyst(raw_incident_json)
    
    return formatted_output
```

**Why this approach?**
- **Local mode**: Direct Python function calls work without cloud infrastructure.
- **Cloud mode**: In the future, these would become remote Reasoning Engine calls.
- **Readability**: The intent (route to specialist) is clear.

**System Instructions** (prompt engineering):
```python
def get_system_instruction(self):
    return [
        "You are the Chief BankOps Dispatcher.",
        "1. Inspect the incident summary for intent.",
        "2. Route infrastructure and performance issues to the Incident Analyst.",
        "3. Route authentication, unauthorized access, or attack-like activity to the Security Analyst.",
        "4. Present the selected specialist report back to the engineering team.",
        f"5. Keep all timestamps in {self.settings.timezone}.",
    ]
```

This is the **role and behavior prompt** that tells the Gemini model how to behave. In cloud mode, Vertex AI uses this to shape model output.

---

### `agents/incident_analyst.py` — Infrastructure Specialist

**Purpose**: Investigate infrastructure incidents using the workflow: Fetch logs → Extract fault → Retrieve runbook → Synthesize fix.

**System Instruction** (encodes the workflow):
```python
def get_system_instruction(self):
    return [
        "IDENTITY: You are the Senior Incident Analyst at the Bank's Stockholm Operations Center.",
        "",
        "OPERATIONAL WORKFLOW:",
        "1. DISCOVERY: Call 'fetch_recent_logs' with the incident timestamp.",
        "2. ANALYSIS: Parse logs to identify the Primary Fault String (Connection Reset, Timeout, etc).",
        "3. RETRIEVAL: Use 'get_remediation_steps' with that fault string.",
        "4. SYNTHESIS: Compare logs with runbook; produce a fix plan.",
        "",
        "CONSTRAINTS & SAFETY:",
        "- Do not invent remediation absent from runbook output.",
        "- If no approved protocol found, state: 'Escalate to L3 Engineer.'",
        "- Final output must include Incident Root Cause and Step-by-Step Remediation.",
        f"- Always operate in {self.settings.timezone}.",
    ]
```

**Why this structure?** The prompt explicitly orders the workflow steps. This guides the model to reason in a structured way, reducing hallucination.

**Tool Definitions** (agent interface):
```python
def get_tool_definitions(self):
    return [
        FunctionDeclaration(
            name="fetch_recent_logs",
            description="Fetch recent logs around the incident timestamp...",
            parameters={
                "type": "object",
                "properties": {
                    "incident_timestamp": {
                        "type": "string",
                        "description": "UTC timestamp associated with the anomaly investigation"
                    }
                },
                "required": ["incident_timestamp"],
            },
        ),
        FunctionDeclaration(
            name="get_remediation_steps",
            description="Retrieve the approved infrastructure remediation guidance...",
            parameters={
                "type": "object",
                "properties": {
                    "error_message": {
                        "type": "string",
                        "description": "The primary infrastructure error found in the logs"
                    }
                },
                "required": ["error_message"],
            },
        ),
    ]
```

**The `query` method** (local reasoning path):
```python
def query(self, input_text: str) -> str:
    self.set_up()
    
    # Parse the incident payload (could be JSON or dict repr)
    payload = self._parse_incident_payload(input_text)
    
    # Extract the timestamp from the incident
    timestamp = self._extract_timestamp(payload, input_text)
    
    # Step 1: DISCOVERY - Fetch logs
    logs = fetch_recent_logs(timestamp)
    
    # Step 2: ANALYSIS - Identify fault
    fault_string = self._identify_primary_fault(logs)
    
    # Step 3: RETRIEVAL - Get runbook
    runbook = get_remediation_steps(fault_string)
    
    # Step 4: SYNTHESIS - Format report
    return formatted_report
```

**Fault Identification** (pattern matching):
```python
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
```

This is **local reasoning** (happens on agent, not LLM). The agent regex-searches the logs for known patterns, then uses that fault string to look up guidance. This keeps the agent grounded in observed data, reducing hallucination.

---

### `agents/security_analyst.py` — Security Specialist

**Purpose**: Investigate security incidents using the workflow: Fetch logs → Extract signal → Retrieve policy → Synthesize risk report.

**Structure** mirrors `IncidentAnalyst`, but with security-specific customizations:

**System Instruction**:
```python
def get_system_instruction(self):
    return [
        "IDENTITY: You are the Senior Security Analyst in the BankOps Security Operations Cell.",
        "You focus on access anomalies, credential abuse, and policy-compliant escalation.",
        "",
        "OPERATIONAL WORKFLOW:",
        "1. DISCOVERY: First inspect recent access logs around the anomaly timestamp.",
        "2. ANALYSIS: Identify the dominant security signature (Unauthorized, credential stuffing, etc).",
        "3. RETRIEVAL: Use that signature to fetch the approved security policy guidance.",
        "4. SYNTHESIS: Produce a concise risk report and escalate only according to policy.",
        "",
        "CONSTRAINTS & SAFETY:",
        "- Do not suggest blocking infrastructure unless the policy explicitly authorizes it.",
        "- Final output must include Risk Assessment and Approved Next Step.",
        f"- Always operate in {self.settings.timezone}.",
    ]
```

Notice the **constraints** emphasize compliance: "Do not suggest blocking unless policy explicitly authorizes it." This prevents the agent from taking unauthorized actions.

**Tool Definitions**: Same names as IncidentAnalyst, but different behavior:
```python
def get_tool_definitions(self):
    return [
        FunctionDeclaration(
            name="fetch_recent_logs",
            description="Fetch recent logs around a suspicious authentication spike.",
            ...
        ),
        FunctionDeclaration(
            name="get_security_guidance",  # Different from incident analyst's "get_remediation_steps"
            description="Retrieve approved security policy guidance for an access anomaly.",
            ...
        ),
    ]
```

**Signal Identification** (security-specific):
```python
@staticmethod
def _identify_security_signal(logs: str) -> str:
    candidate_patterns = [
        r"Unauthorized",
        r"credential stuffing",
        r"Authentication failure",
        r"401",
    ]
    for pattern in candidate_patterns:
        match = re.search(pattern, logs, flags=re.IGNORECASE)
        if match:
            return match.group(0)
    return "Unknown security anomaly"
```

**Key Difference**: `get_security_guidance()` instead of `get_remediation_steps()`. This ensures the knowledge base returns security-categorized content, not infrastructure runbooks.

---

### `agents/actor.py` — Action Layer (Dry-Run)

**Purpose**: Separate analysis from actuation. Analysts produce reports; the actor translates those into actions.

```python
class BankOpsActor:
    """A dry-run action agent that turns approved analyst outputs into operational follow-ups."""
    
    def query(self, input_text: str) -> str:
        self.set_up()
        payload = self._parse_request(input_text)
        action = payload.get("action", "create_incident_ticket")
        
        if action == "notify_security_lead":
            return notify_security_lead(payload.get("summary"))
        
        return create_incident_ticket(
            title=payload.get("title"),
            summary=payload.get("summary"),
            severity=payload.get("severity", "medium"),
        )
```

**Why separate the actor?**
1. **Auditability**: Analysis and action are tracked separately.
2. **Safety**: In production, the actor would integrate with real ticket systems. By separating it, you can test analysis without triggering real actions.
3. **Modularity**: If you want to add another action type (e.g., "auto_rollback"), you add it to the actor, not the analysts.

---

## Tools Layer

### `tools/log_tool.py` — Fetch Logs (Dual Mode)

**Purpose**: Provide logs to analysts. Works in both mock and cloud mode.

**Mock Data** (deterministic, repeatable):
```python
_MOCK_LOG_WINDOWS = {
    "2008-11-09 21:00:00": [
        ("2008-11-09 20:59:58+00:00", "WARNING", "DB pool saturation detected on payments-primary."),
        ("2008-11-09 20:59:56+00:00", "ERROR", "Connection Reset while reading from session store."),
        # ... more logs ...
    ],
    "2008-11-09 21:05:00": [
        ("2008-11-09 21:04:59+00:00", "WARNING", "401 Unauthorized burst from origin 10.4.5.99."),
        # ... more logs ...
    ],
}
```

**Why mock data?** It provides deterministic output for:
- Local testing without GCP setup.
- Reproducible agent behavior across test runs.
- Understanding the flow without cloud infrastructure.

**Dual-Mode Logic**:
```python
def fetch_recent_logs(timestamp: str, limit: int = 10) -> str:
    settings = get_settings()
    
    if settings.use_mock_data or bigquery is None:
        return _get_mock_logs(timestamp)  # Return mock
    
    # Cloud mode: query BigQuery
    client = bigquery.Client(project=settings.project_id)
    sql = f"""
        SELECT timestamp, level, content
        FROM {settings.raw_logs_table_fqn}
        WHERE timestamp <= TIMESTAMP(@incident_timestamp)
        ORDER BY timestamp DESC
        LIMIT @limit
    """
    query_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("incident_timestamp", "STRING", timestamp),
            bigquery.ScalarQueryParameter("limit", "INT64", limit),
        ]
    )
    results = client.query(sql, job_config=query_config).result()
    log_summary = "\n".join(
        f"[{row.timestamp}] {row.level}: {row.content}" for row in results
    )
    return log_summary if log_summary else "No logs found for this window."
```

**Parameterized Queries**: Uses `bigquery.ScalarQueryParameter` to prevent SQL injection and ensure proper type conversion.

**Format**: Logs returned as human-readable strings so analysts can parse them:
```
[2008-11-09 20:59:58+00:00] WARNING: DB pool saturation detected on payments-primary.
[2008-11-09 20:59:56+00:00] ERROR: Connection Reset while reading from session store.
```

---

### `tools/runbook_tool.py` — Retrieve Knowledge (Vector Search)

**Purpose**: Find relevant runbooks or security policies using semantic similarity.

**Local Mock Mode**:
```python
def _read_local_knowledge(doc_category: str) -> str:
    knowledge_path = _KNOWLEDGE_FILES[doc_category]  # Load from disk
    return knowledge_path.read_text(encoding="utf-8").strip()

def search_knowledge_base(search_query: str, doc_category: str) -> str:
    settings = get_settings()
    if settings.use_mock_data or bigquery is None:
        content = _read_local_knowledge(doc_category)
        lowered_query = search_query.lower()
        
        if doc_category == "SYSTEM" and any(
            token in lowered_query for token in ("connection reset", "timeout", "cache")
        ):
            return content
        
        if doc_category == "SECURITY" and any(
            token in lowered_query for token in ("unauthorized", "credential", "attack")
        ):
            return content
        
        return f"No {doc_category.lower()} guidance matched the query: {search_query}"
    
    # Cloud mode: BigQuery vector search (next section)
```

**Cloud Mode** (BigQuery Vector Search):
```python
sql = f"""
    SELECT content
    FROM {settings.knowledge_table_fqn}
    WHERE doc_category = @doc_category
    ORDER BY ML.DISTANCE(
        embedding,
        (
            SELECT ml_generate_embedding_result
            FROM ML.GENERATE_EMBEDDING(
                MODEL {settings.embedding_model_fqn},
                (SELECT @search_query AS content),
                STRUCT('RETRIEVAL_QUERY' AS task_type)
            )
        ),
        'COSINE'
    ) ASC
    LIMIT 1
"""
```

**How This Works**:
1. Generate embedding for `@search_query` (the fault string) using Gemini embedding model.
2. Compare it to embeddings of stored knowledge documents using COSINE similarity.
3. Return the document with the smallest distance (most similar).
4. `LIMIT 1` returns only the closest match.

**Helper Functions**:
```python
def get_remediation_steps(error_message: str) -> str:
    """Return the closest system runbook for an infrastructure fault."""
    return search_knowledge_base(search_query=error_message, doc_category="SYSTEM")

def get_security_guidance(error_message: str) -> str:
    """Return the closest security policy for an access fault."""
    return search_knowledge_base(search_query=error_message, doc_category="SECURITY")
```

**Key Insight**: The **same function** (`search_knowledge_base`) powers both analysts, but the `doc_category` filter ensures:
- IncidentAnalyst only gets system runbooks.
- SecurityAnalyst only gets security policies.

This is **least privilege** in action.

---

### `tools/actions.py` — Dry-Run Actions

**Purpose**: Show how analyst outputs would trigger downstream actions (tickets, notifications).

```python
def create_incident_ticket(title: str, summary: str, severity: str = "medium") -> str:
    """Create a dry-run incident ticket payload."""
    ticket_id = f"INC-{uuid4().hex[:8].upper()}"
    created_at = datetime.now(timezone.utc).isoformat()
    return (
        f"Created dry-run incident ticket {ticket_id}\n"
        f"Severity: {severity}\n"
        f"Created At (UTC): {created_at}\n"
        f"Title: {title}\n"
        f"Summary: {summary}"
    )

def notify_security_lead(alert_summary: str) -> str:
    """Return the message that would be sent to security lead."""
    created_at = datetime.now(timezone.utc).isoformat()
    return (
        "Security lead notification prepared (dry-run)\n"
        f"Queued At (UTC): {created_at}\n"
        f"Alert Summary: {alert_summary}"
    )
```

**Why dry-run?**
- In local mode, you don't have real integrations.
- In production, you'd replace these with real API calls.
- The dry-run format shows **exactly** what would be sent, so you can verify correctness before deploying to production.

---

## Knowledge Base

### `knowledge/system_incidents.md` — Infrastructure Runbook

```markdown
When the infrastructure team notices 'Connection Reset' errors, it typically indicates 
the database is struggling under load. In these scenarios, the standard procedure is to 
perform a graceful restart of the service to clear the connection pool. However, if the 
logs show 'Timeout' but no reset, we should first try to clear the cache before 
considering a full restart.
```

**Why natural language?** Humans write and review operational procedures in natural language. Vector embeddings allow agents to find the right guidance without exact keyword matching.

**In cloud mode**, this content is:
1. Converted to embedding vector via Gemini embedding model.
2. Stored in BigQuery `agent_knowledge_base` table.
3. Retrieved via vector search when agent needs guidance.

---

### `knowledge/security_policies.md` — Security Policy

```markdown
Our security stance is zero-tolerance for credential stuffing. If we see a pattern of 
'Unauthorized' errors from the same origin, it's likely an automated attack. The protocol 
is to notify the security lead via our internal communications channel immediately. Do not 
attempt to block the IP without human approval, just ensure the alert is sent.
```

**Key insight**: The policy **explicitly forbids** autonomous IP blocking. It requires human approval. This is encoded as a constraint in the SecurityAnalyst's system instruction: "Do not suggest blocking infrastructure unless the policy explicitly authorizes it."

---

## Deployment

### `scripts/load_knowledge.py` — Embed Knowledge into BigQuery

**Purpose**: One-time script to populate the knowledge base table with embeddings.

**Workflow**:
```python
def load_and_embed() -> None:
    settings = get_settings()
    client = bigquery.Client(project=settings.project_id)
    
    files = {
        "SYSTEM": KNOWLEDGE_DIR / "system_incidents.md",
        "SECURITY": KNOWLEDGE_DIR / "security_policies.md",
    }
    
    # 1. Clear existing knowledge
    delete_sql = f"DELETE FROM {settings.knowledge_table_fqn} WHERE TRUE"
    client.query(delete_sql).result()
    
    # 2. For each knowledge file
    for category, file_path in files.items():
        content = file_path.read_text(encoding="utf-8")
        
        # 3. Generate embedding via Gemini + insert into BigQuery
        insert_sql = f"""
            INSERT INTO {settings.knowledge_table_fqn} (doc_category, content, embedding)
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
        # ... execute query ...
```

**Key Points**:
- Runs **only once** after Terraform provisioning.
- Clears and repopulates the table (idempotent).
- Uses `'RETRIEVAL_DOCUMENT'` as task type (tells Gemini to generate embeddings optimized for document retrieval).

**Usage**:
```bash
# After Terraform creates resources and before first cloud-mode run
python3 scripts/load_knowledge.py
```

---

### `scripts/deploy_analyst.py` — Deploy Single Agent

**Purpose**: Package IncidentAnalyst into Vertex AI Reasoning Engine.

```python
def deploy() -> str:
    settings = get_settings()
    vertexai.init(
        project=settings.project_id,
        location=settings.location,
        staging_bucket=settings.staging_bucket,
    )
    
    analyst_instance = IncidentAnalyst(
        project_id=settings.project_id,
        location=settings.location
    )
    
    remote_agent = reasoning_engines.ReasoningEngine.create(
        analyst_instance,
        display_name="BankOps-Incident-Analyst",
        description="Managed specialist for infrastructure log analysis",
        requirements=str(ROOT_DIR / "requirements.txt"),
        extra_packages=[
            str(ROOT_DIR / "agents"),
            str(ROOT_DIR / "tools"),
            str(ROOT_DIR / "config.py"),
        ],
    )
    
    # Save resource name for later invocation
    resource_file = ROOT_DIR / "agents" / "incident_analyst_resource_id.txt"
    resource_file.write_text(remote_agent.resource_name, encoding="utf-8")
    
    return remote_agent.resource_name
```

**What Happens**:
1. SDK packages agent class + dependencies into container image.
2. Uploads image and `requirements.txt` to GCS staging bucket.
3. Creates managed Reasoning Engine container.
4. Returns resource name (e.g., `projects/12345/locations/europe-west1/reasoningEngines/abc123`).

**Resource Name Saved**: Later, you can invoke the agent by resource name without redeploying.

---

### `scripts/deploy_agents.py` — Deploy All Agents

**Purpose**: Package all three agents (Supervisor + 2 specialists) into managed engines.

```python
def _deploy_engine(instance, display_name: str, description: str) -> str:
    remote_engine = reasoning_engines.ReasoningEngine.create(
        instance,
        display_name=display_name,
        description=description,
        requirements=str(ROOT_DIR / "requirements.txt"),
        extra_packages=[
            str(ROOT_DIR / "agents"),
            str(ROOT_DIR / "tools"),
            str(ROOT_DIR / "config.py"),
        ],
    )
    return remote_engine.resource_name

def deploy_all() -> dict:
    settings = get_settings()
    vertexai.init(
        project=settings.project_id,
        location=settings.location,
        staging_bucket=settings.staging_bucket,
    )
    
    resources = {
        "incident_analyst": _deploy_engine(
            IncidentAnalyst(settings.project_id, settings.location),
            display_name="BankOps-Incident-Analyst",
            description="...",
        ),
        "security_analyst": _deploy_engine(
            SecurityAnalyst(settings.project_id, settings.location),
            display_name="BankOps-Security-Analyst",
            description="...",
        ),
        "supervisor": _deploy_engine(
            BankOpsSupervisor(settings.project_id, settings.location),
            display_name="BankOps-Supervisor",
            description="...",
        ),
    }
    
    # Save to JSON for future reference
    resource_file = ROOT_DIR / "agents" / "reasoning_engine_resources.json"
    resource_file.write_text(json.dumps(resources, indent=2), encoding="utf-8")
    
    return resources
```

**Output** (`agents/reasoning_engine_resources.json`):
```json
{
  "incident_analyst": "projects/12345/locations/europe-west1/reasoningEngines/abc",
  "security_analyst": "projects/12345/locations/europe-west1/reasoningEngines/def",
  "supervisor": "projects/12345/locations/europe-west1/reasoningEngines/ghi"
}
```

Later, you can invoke these by resource name without redeploying.

---

## Infrastructure

### `terraform/main.tf` — Cloud Resources as Code

**10 Resource Groups** (already covered in DESIGN_DECISIONS.md, but here's the flow):

1. **Dataset** (`google_bigquery_dataset`): Stores logs and knowledge in `europe-west1`.
2. **Connection** (`google_bigquery_connection`): Service account identity for BigQuery↔AI communication.
3. **IAM Permission** (`google_project_iam_member`): Grants connection service account Vertex AI access.
4. **Propagation Delay** (`time_sleep`): Waits 30 seconds for IAM to sync globally.
5. **Knowledge Table** (`google_bigquery_table`): Schema with doc_category, content, embedding columns.
6. **Embedding Model** (`google_bigquery_routine`): Stored procedure that creates remote Gemini model.
7. **Model Initialization** (`null_resource` + provisioner): Executes the routine to create the model.
8. **Staging Bucket** (`google_storage_bucket`): Holds agent code + dependencies for deployment.

**Example: Knowledge Table Schema**:
```hcl
resource "google_bigquery_table" "agent_knowledge_base" {
  dataset_id = google_bigquery_dataset.aiops_dataset.dataset_id
  table_id   = "agent_knowledge_base"

  schema = <<EOF
[
  {"name": "doc_category", "type": "STRING", "mode": "REQUIRED"},
  {"name": "content", "type": "STRING", "mode": "REQUIRED"},
  {"name": "embedding", "type": "FLOAT64", "mode": "REPEATED"}
]
EOF
}
```

**Why stored procedure for embedding model?**
```hcl
definition_body = <<EOF
    CREATE OR REPLACE MODEL `${google_bigquery_dataset.aiops_dataset.dataset_id}.embedding_model`
    REMOTE WITH CONNECTION `europe-west1.ai-bridge`
    OPTIONS (ENDPOINT = 'gemini-embedding-001');
EOF
```

This creates a **remote model** (Gemini) accessible via the BigQuery connection. The model lives on Google's infrastructure; BigQuery can call it without leaving the Google Cloud ecosystem.

---

## Testing

### `tests/test_bankops_flow.py` — Unit Tests (Local Mode)

**Purpose**: Verify behavior without cloud infrastructure.

```python
class BankOpsFlowTests(unittest.TestCase):
    def test_log_tool_returns_infrastructure_mock_window(self):
        logs = fetch_recent_logs("2008-11-09 21:00:00")
        self.assertIn("Connection Reset", logs)
    
    def test_runbook_tool_returns_system_guidance(self):
        guidance = get_remediation_steps("Connection Reset")
        self.assertIn("graceful restart", guidance)
    
    def test_incident_analyst_generates_report(self):
        report = call_incident_analyst(
            str({
                "timestamp": "2008-11-09 21:00:00",
                "anomaly": "Log volume spike",
                "details": "Actual: 58 logs | Expected Max: 43.51",
            })
        )
        self.assertIn("Incident Analyst Report", report)
        self.assertIn("Incident Root Cause", report)
        self.assertIn("Step-by-Step Remediation", report)
    
    def test_supervisor_routes_security_case(self):
        supervisor = BankOpsSupervisor()
        report = supervisor.resolve(
            str({
                "timestamp": "2008-11-09 21:05:00",
                "anomaly": "Unauthorized access spike",
                "details": "401 errors clustered from one origin.",
            })
        )
        self.assertIn("Selected Specialist: Security Analyst", report)
```

**Key Insight**: All tests run **locally** with `BANKOPS_USE_MOCK_DATA=1`. No GCP credentials needed, no external dependencies.

**Test Coverage**:
- Tools return expected data.
- Agents produce properly formatted reports.
- Supervisor routes correctly.
- Actor creates tickets and sends notifications.

---

## Entrypoint

### `main.py` — Demo Runner

```python
def run_local_demo() -> None:
    settings = get_settings()
    supervisor = BankOpsSupervisor(settings.project_id, settings.location)
    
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
        print("\n--- FINAL BANKOPS RESOLUTION ---")
        print(supervisor.resolve(str(incident)))

if __name__ == "__main__":
    run_local_demo()
```

**Flow**:
1. Create supervisor instance.
2. For each incident, call `supervisor.resolve()`.
3. Supervisor routes to specialist.
4. Specialist fetches logs, identifies fault/signal, retrieves guidance, synthesizes report.
5. Print formatted output.

**Output Example**:
```
BankOps Supervisor Resolution
Selected Specialist: Incident Analyst

Incident Analyst Report
Incident Timestamp (UTC): 2008-11-09 21:00:00
Incident Root Cause: Connection Reset

Evidence from Logs:
[2008-11-09 20:59:58+00:00] WARNING: DB pool saturation detected on payments-primary.
[2008-11-09 20:59:56+00:00] ERROR: Connection Reset while reading from session store.
...

Step-by-Step Remediation:
When the infrastructure team notices 'Connection Reset' errors, it typically indicates 
the database is struggling under load. In these scenarios, the standard procedure is to 
perform a graceful restart of the service to clear the connection pool...
```

---

## Summary: The Data Flow

```
main.py (incident)
    ↓
supervisor.resolve()
    ↓
supervisor._route_incident()  → keyword-based routing
    ↓
call_incident_analyst() or call_security_analyst()
    ↓
IncidentAnalyst.query() or SecurityAnalyst.query()
    ↓
fetch_recent_logs(timestamp)  → Mock or BigQuery
    ↓
_identify_primary_fault() or _identify_security_signal()  → regex pattern match
    ↓
get_remediation_steps() or get_security_guidance()  → search_knowledge_base()
    ↓
Mock keyword match OR BigQuery vector search
    ↓
Return guidance
    ↓
Synthesize report
    ↓
Print formatted output
```

Each layer is independent and testable. The dual-mode design allows learning locally and scaling to production.


