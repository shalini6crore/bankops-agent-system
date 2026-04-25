# BankOps Learning Journey: Complete Understanding

This document is your **starting point** for understanding this project from first principles.

---

## What is BankOps Investigator?

**One-liner**: A multi-agent AIOps system that automates banking incident investigation by routing infrastructure and security incidents to specialist agents that reason about logs and retrieve approved guidance.

**The Problem it Solves**:
- Banking systems have **downtime costs** (lost transactions, customer impact, regulatory penalties).
- Traditional **anomaly detection** (statistical) identifies *that* something is wrong, but not *why*.
- **Manual investigation** by humans (engineers, security teams) takes time (MTTR = Mean Time To Resolution).
- **BankOps Investigator** automates the investigation, reducing MTTR by routing incidents to specialists who reason systematically.

**The Vision** (from Blueprint.md):
- Transition from "Anomaly Detection" (statistical) to "Incident Investigation" (agentic).
- Use **agentic reasoning** (AI agents that reason step-by-step) to interpret human-written runbooks and policies.
- Deploy to **managed cloud infrastructure** (Vertex AI) for enterprise reliability.
- Maintain **banking-grade compliance** (UTC timestamps, sovereign regions, least privilege).

---

## The Big Picture: System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         Incident Flow                            │
│                                                                   │
│  1. Raw Incident                                                 │
│     ↓                                                            │
│  2. BankOpsSupervisor (Chief Dispatcher)                        │
│     ├─→ Keywords: "401", "Unauthorized" → SECURITY TEAM        │
│     └─→ Keywords: "timeout", "connection" → INFRASTRUCTURE TEAM│
│     ↓                                                            │
│  3. Specialist Analysis (Parallel Paths)                        │
│     ├─ Infrastructure Path                                      │
│     │  ├─ Fetch logs from past 10 minutes                       │
│     │  ├─ Extract fault string (regex pattern match)            │
│     │  ├─ Search system runbooks (BigQuery vector search)       │
│     │  └─ Synthesize fix plan                                   │
│     │                                                            │
│     └─ Security Path                                            │
│        ├─ Fetch logs from past 10 minutes                       │
│        ├─ Extract security signal (regex pattern match)         │
│        ├─ Search security policies (BigQuery vector search)     │
│        └─ Synthesize risk report                                │
│     ↓                                                            │
│  4. Report to Engineering Team                                  │
│     Root Cause + Approved Next Steps                            │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
```

---

## The Five Core Design Pillars

### 1. Multi-Agent Specialization
**Concept**: Instead of one monolithic agent, you have specialists (IncidentAnalyst, SecurityAnalyst) each focused on their domain.

**Why?**
- Infrastructure and security are different problems requiring different expertise.
- Least privilege: each agent only sees domain-relevant tools and knowledge.
- Reduced hallucination: agent isn't confused by mixing unrelated context.

**In Code**:
- `agents/supervisor.py`: Routes based on keywords.
- `agents/incident_analyst.py`: Has access to system runbooks, not security policies.
- `agents/security_analyst.py`: Has access to security policies, not operational runbooks.

---

### 2. Structured Workflow (Blueprint Lifecycle)
**Concept**: Every agent follows the same lifecycle: `__init__` (config) → `set_up()` (initialization) → `query()` (reasoning).

**Why?**
- Consistent interface makes agents easier to understand and maintain.
- Lazy initialization allows testing without cloud infrastructure.
- Scalable: same pattern works locally, in containers, on Vertex AI.

**In Code**:
```python
class IncidentAnalyst:
    def __init__(self, project_id, location):
        self.project_id = project_id
        self._is_ready = False
    
    def set_up(self):
        if self._is_ready:
            return self
        # Initialize models, tools, etc.
        self._is_ready = True
        return self
    
    def query(self, input_text):
        self.set_up()  # Ensure ready
        # Perform reasoning
        return result
```

---

### 3. Dual Runtime Modes (Local + Cloud)
**Concept**: Same codebase works locally (for learning) and in cloud (for production).

**Local Mode** (default):
- Uses mock data from Python dicts.
- Reads knowledge from local `.md` files.
- No cloud credentials needed.
- Perfect for learning and testing.

**Cloud Mode** (after Terraform + setup):
- Queries BigQuery for real logs.
- Performs vector search for guidance.
- Initializes Vertex AI models.
- Deployed as managed engines.

**Why?**
- Beginners learn without AWS/GCP friction.
- Production uses cloud-scale infrastructure.
- Same tests pass in both modes.

---

### 4. Knowledge Retrieval (Vector Search / RAG)
**Concept**: Runbooks and policies are embedded as vectors; agent queries use semantic similarity, not keyword matching.

**Why?**
- Human-written guidance is natural language.
- Vector embeddings capture **meaning**, not just keywords.
- Agent can find relevant guidance even with paraphrased queries.

**In Practice**:
1. Knowledge files (`knowledge/system_incidents.md`, `knowledge/security_policies.md`) are converted to embeddings via Gemini.
2. Stored in BigQuery table with schema: `doc_category`, `content`, `embedding`.
3. Agent queries: `get_remediation_steps("Connection Reset")`.
4. Tool searches: finds closest matching embedding, returns content.

---

### 5. Interface-First Tool Design (MCP)
**Concept**: Agents declare tool interfaces (`FunctionDeclaration`) without hardcoding implementation.

**Why?**
- Separation of concerns: agents reason, tools execute.
- Reusable: same tool can serve multiple agents.
- Testable: mock tool behavior independently.

**In Code**:
```python
# Agent declares interface
def get_tool_definitions(self):
    return [
        FunctionDeclaration(
            name="fetch_recent_logs",
            description="Fetch logs around timestamp",
            parameters={...}
        ),
        FunctionDeclaration(
            name="get_remediation_steps",
            description="Retrieve runbook for error",
            parameters={...}
        ),
    ]

# Tool implements interface
def fetch_recent_logs(timestamp: str) -> str:
    if use_mock_data:
        return _MOCK_LOG_WINDOWS[timestamp]  # Local
    else:
        return client.query(...)  # Cloud
```

---

## How Data Flows Through the System

### Example 1: Infrastructure Incident

```
Input Incident:
{
  "timestamp": "2008-11-09 21:00:00",
  "anomaly": "Log volume spike",
  "details": "Actual: 58 logs | Expected Max: 43.51",
}
↓
Supervisor Routes:
  Keywords: none of ["401", "unauthorized", "credential", "attack"]
  → Route to IncidentAnalyst
↓
IncidentAnalyst.query():
  1. Extract timestamp: "2008-11-09 21:00:00"
  2. fetch_recent_logs("2008-11-09 21:00:00")
     → Returns mock logs (or BigQuery results)
  3. _identify_primary_fault(logs)
     → Regex search finds "Connection Reset"
  4. get_remediation_steps("Connection Reset")
     → Vector search (or mock) returns system runbook
  5. Synthesize report
↓
Output Report:
Incident Analyst Report
Incident Timestamp (UTC): 2008-11-09 21:00:00
Incident Root Cause: Connection Reset

Evidence from Logs:
[2008-11-09 20:59:58+00:00] WARNING: DB pool saturation detected...
[2008-11-09 20:59:56+00:00] ERROR: Connection Reset while reading...

Step-by-Step Remediation:
When the infrastructure team notices 'Connection Reset' errors...
[full runbook text]
```

### Example 2: Security Incident

```
Input Incident:
{
  "timestamp": "2008-11-09 21:05:00",
  "anomaly": "Unauthorized access spike",
  "details": "401 errors clustered from one origin.",
}
↓
Supervisor Routes:
  Keywords: "401" matches security keywords
  → Route to SecurityAnalyst
↓
SecurityAnalyst.query():
  1. Extract timestamp: "2008-11-09 21:05:00"
  2. fetch_recent_logs("2008-11-09 21:05:00")
     → Returns mock logs or BigQuery results
  3. _identify_security_signal(logs)
     → Regex search finds "Unauthorized"
  4. get_security_guidance("Unauthorized")
     → Vector search (or mock) returns security policy
  5. Synthesize risk report
↓
Output Report:
Security Analyst Report
Incident Timestamp (UTC): 2008-11-09 21:05:00
Risk Assessment: Suspicious access activity tied to 'Unauthorized'.

Evidence from Logs:
[2008-11-09 21:04:59+00:00] WARNING: 401 Unauthorized burst from origin 10.4.5.99.
[2008-11-09 21:04:56+00:00] ERROR: Unauthorized login attempt for user svc-payments.

Approved Next Step:
Our security stance is zero-tolerance for credential stuffing...
[full security policy text]
```

---

## Key Files and Their Roles

| File | Role | Key Concept |
|------|------|-------------|
| `config.py` | Central settings | Frozen dataclass, environment-based, FQN properties |
| `agents/supervisor.py` | Dispatcher | Keyword routing to specialists |
| `agents/incident_analyst.py` | Infrastructure specialist | 4-step workflow: Fetch→Identify→Retrieve→Synthesize |
| `agents/security_analyst.py` | Security specialist | 4-step workflow: Fetch→Identify→Retrieve→Synthesize |
| `agents/actor.py` | Action layer | Separate analysis from actuation (dry-run) |
| `tools/log_tool.py` | Dual-mode logs | Mock or BigQuery, parameterized queries |
| `tools/runbook_tool.py` | Dual-mode knowledge | Mock keyword match or BigQuery vector search |
| `tools/actions.py` | Action implementation | Dry-run tickets and notifications |
| `knowledge/*.md` | Operational guidance | Natural language runbooks and policies |
| `scripts/load_knowledge.py` | Knowledge embedding | Converts `.md` to vectors, loads to BigQuery |
| `scripts/deploy_analyst.py` | Deploy one agent | Packages agent to Vertex AI Reasoning Engine |
| `scripts/deploy_agents.py` | Deploy all agents | Packages supervisor + specialists |
| `terraform/main.tf` | Infrastructure as Code | Dataset, connection, embedding model, staging bucket |
| `tests/test_bankops_flow.py` | Unit tests | Local mode, no GCP credentials |
| `main.py` | Demo runner | Two sample incidents through supervisor |

---

## Quick Reference: Important Concepts

### Frozen Dataclass (config.py)
```python
@dataclass(frozen=True)
class BankOpsSettings:
    project_id: str
    # ... fields ...

# Once created, cannot be modified
settings = BankOpsSettings(project_id="my-project")
settings.project_id = "other"  # ❌ Raises FrozenInstanceError
```
**Why**: In production, config changes mid-run are dangerous. Frozen enforces immutability.

### FQN Properties (config.py)
```python
@property
def raw_logs_table_fqn(self) -> str:
    return f"`{self.project_id}.{self.dataset_id}.{self.raw_logs_table}`"

# Usage:
sql = f"SELECT * FROM {settings.raw_logs_table_fqn}"
```
**Why**: BigQuery requires backtick-quoted fully-qualified names. Centralize to prevent typos.

### Lazy Initialization (agents)
```python
def set_up(self):
    if self._is_ready:
        return self
    
    # Only initialize if not already done
    if self.settings.enable_vertex_reasoning:
        vertexai.init(...)
        self.model = GenerativeModel(...)
    
    self._is_ready = True
    return self
```
**Why**: Supports testing without cloud setup; deployed engines initialize once and reuse.

### Mock Data (tools)
```python
_MOCK_LOG_WINDOWS = {
    "2008-11-09 21:00:00": [
        ("2008-11-09 20:59:58+00:00", "WARNING", "..."),
        ("2008-11-09 20:59:56+00:00", "ERROR", "Connection Reset..."),
    ],
}

# Deterministic, repeatable output for testing
logs = fetch_recent_logs("2008-11-09 21:00:00")  # Always same output
```
**Why**: Allows offline learning; reproduces exact scenarios for testing.

### Vector Search Query (runbook_tool.py)
```sql
SELECT content
FROM knowledge_table
WHERE doc_category = 'SYSTEM'
ORDER BY ML.DISTANCE(
    embedding,
    (SELECT embedding_of_query),
    'COSINE'
) ASC
LIMIT 1
```
**Why**: Semantic similarity; finds relevant guidance even with paraphrased queries.

### Environment-Based Mode Selection (tools)
```python
def fetch_recent_logs(timestamp):
    settings = get_settings()
    if settings.use_mock_data or bigquery is None:
        return _get_mock_logs(timestamp)
    else:
        return query_bigquery(timestamp)
```
**Why**: Same code works locally (mock) and in production (BigQuery).

---

## Learning Path Recommended

### Phase 1: Understand the Architecture (You Are Here)
- [ ] Read `DESIGN_DECISIONS.md` to understand the "why" behind each choice.
- [ ] Read `FILE_BY_FILE.md` for line-by-line explanation of each component.
- [ ] Run `python3 main.py` locally to see it in action.

### Phase 2: Explore Local Mode
```bash
# Install dependencies
python3 -m pip install -r requirements.txt

# Run demo (uses mock data)
python3 main.py

# Run tests (no GCP needed)
python3 -m unittest discover -s tests

# Modify knowledge files to see how agents respond
# Edit knowledge/system_incidents.md
# Run tests again to verify behavior changes
```

### Phase 3: Understand Cloud Architecture
- [ ] Review `terraform/main.tf` to understand cloud resources.
- [ ] Study `config.py` to see how environment variables control mode.
- [ ] Trace the difference between mock and BigQuery code paths in `tools/`.

### Phase 4: Deploy to Cloud (When Ready)
```bash
# Set up GCP project
export BANKOPS_PROJECT_ID=my-project

# Provision infrastructure
cd terraform
terraform init
terraform apply -var="project_id=$BANKOPS_PROJECT_ID"

# Load knowledge into BigQuery
python3 scripts/load_knowledge.py

# Deploy agents
python3 scripts/deploy_agents.py

# Test cloud mode
export BANKOPS_USE_MOCK_DATA=0
export BANKOPS_ENABLE_VERTEX_REASONING=1
python3 main.py
```

### Phase 5: Extend and Customize
- [ ] Add a new specialist (e.g., NetworkAnalyst for network faults).
- [ ] Add new knowledge categories (e.g., "COMPLIANCE").
- [ ] Change the routing logic in supervisor.
- [ ] Integrate with real ticket systems.

---

## Key Takeaways

1. **Multi-agent systems decompose complex problems** into specialist domains.
2. **The Blueprint lifecycle** (`__init__` → `set_up()` → `query()`) scales from local to cloud.
3. **Dual modes** (mock + cloud) enable learning without infrastructure friction.
4. **Knowledge as vectors** (RAG) grounds agents in enterprise data.
5. **Interface-first tools** (MCP) decouple reasoning from implementation.
6. **Infrastructure as Code** (Terraform) ensures reproducibility and compliance.
7. **Least privilege** (domain-specific tools) reduces hallucination and improves security.
8. **UTC and sovereign regions** satisfy banking regulatory requirements.

---

## Next Steps

1. **Read DESIGN_DECISIONS.md** for deep dives into each architectural pillar.
2. **Read FILE_BY_FILE.md** for detailed code walkthroughs.
3. **Run the local demo**: `python3 main.py`
4. **Run tests**: `python3 -m unittest discover -s tests`
5. **Pick one file** and trace through its logic line-by-line.
6. **Ask questions**: Every design choice has a reason. Dig deeper.

---

## Quick Q&A

**Q: Why mock data and not just skip local testing?**
A: Mock data allows learning without GCP setup, debugging without cloud costs, and reproducible testing without flaky cloud resources.

**Q: Why separate the actor layer?**
A: Separates concerns: analysis vs. actuation. Allows testing analysis without triggering real actions. In production, actor integrates with real systems.

**Q: Why vector search instead of keyword matching?**
A: Vector search captures meaning. An agent might search for "DB connection timeout" and find runbooks about "connection pool saturation" because they're semantically related.

**Q: Why Vertex AI Reasoning Engine instead of running agents locally?**
A: Managed infrastructure: auto-scaling, built-in tool calling, integrated with BigQuery and other GCP services. No VMs to manage.

**Q: Why frozen dataclass for config?**
A: Immutability prevents bugs from accidental config mutations. Critical in production systems where state consistency is essential.

**Q: Why UTC everywhere?**
A: Banking incident timelines must be unambiguous. UTC avoids timezone confusion across global operations.

**Q: Why both "Connection Reset" and "Timeout" patterns in infrastructure?**
A: Different faults, different remedies. Connection Reset usually means restart; Timeout might mean clear cache first. Pattern matching captures this domain knowledge.

**Q: Can I deploy just one specialist without the supervisor?**
A: Yes. See `scripts/deploy_analyst.py`. Useful for testing or for systems that don't need routing.

---

## Resources

- **Google Cloud Vertex AI**: https://cloud.google.com/vertex-ai
- **BigQuery Vector Search**: https://cloud.google.com/bigquery/docs/vector-search
- **Terraform Google Provider**: https://registry.terraform.io/providers/hashicorp/google/latest/docs
- **Model Context Protocol (MCP)**: https://spec.modelcontextprotocol.io/
- **Gemini API**: https://ai.google.dev/

---

**Happy learning!** This project is designed to teach enterprise AI patterns. Take your time, ask questions, and build on these foundations.


