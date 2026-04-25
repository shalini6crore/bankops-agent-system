Master Blueprint: BankOps Investigator (AIOps Agentic System)

1. Project Vision & PurposeGoal: 

Build a production-grade, multi-agent AIOps system called "BankOps Investigator."
Purpose: To automate the transition from "Anomaly Detection" (statistical) to "Incident Investigation" (agentic). 
The system must interpret human-language runbooks and execute technical investigations to reduce Mean Time to Resolution (MTTR).
Standard: Banking/Enterprise-grade. 
This means Infrastructure as Code (Terraform), explicit environment separation, strict security compliance, and modular, decoupled code.

2. Core Architectural PillarsInfrastructure as Code (IaC): 

Every GCP resource (BigQuery, Vertex AI connections, GCS Staging Buckets) must be managed via Terraform. 
No manual console changes.
Managed Runtime (ADK): Agents must be deployed to the Vertex AI Reasoning Engine. 
We do not run local loops; we deploy managed "Reasoning Resources."
Model Context Protocol (MCP): Agents must not have hardcoded SQL or internal logic. 
They must use FunctionDeclarations to interact with tools. 
Tools are treated as external resources (BigQuery for logs, Vector Search for knowledge).
Agent-to-Agent (A2A): Implement a Supervisor-Worker pattern. 
The Supervisor is an orchestrator that delegates to specialist analysts (Incident vs. Security) via remote resource calls.

3. Agent Definitions & Lifecycle:

Every agent must follow the Vertex AI Reasoning Engine lifecycle (If there are better practices by the time of implementation, adapt accordingly):
__init__: Captures static project configuration (Project ID, Location).set_up(): 
Initializes the GenerativeModel, Tools, and SystemInstructions within the managed cloud container.
query(input_text): The standard entry point for receiving tasks and returning reasoning.
Specialist Personas:
Supervisor: Intent classifier and dispatcher. Reasons about the incident to choose the correct analyst.
Incident Analyst: SME for infrastructure. Chained logic: Fetch raw logs → Analyze fault → Search system runbooks → Synthesize fix.
Security Analyst: SME for cyber-threats. Chained logic: Analyze access patterns → Search security policy → Synthesize risk report.

4.Implementation Requirements for Copilot (Use latest versions and best practices):

Library: google-cloud-aiplatform>=1.48.0. 
Use the vertexai.preview.reasoning_engines namespace for deployment.
Models: Use gemini-1.5-flash for workers (speed/cost) and gemini-1.5-pro for the Supervisor (complex reasoning).
Knowledge Retrieval (RAG): Use BigQuery Vector Search with ML.DISTANCE and COSINE similarity. 
Knowledge is stored in a doc_category filtered table.
Deployment: Use ReasoningEngine.create() by passing the class instance as a positional argument. 
Include requirements and extra_packages to ensure the cloud container has the agents/ and tools/ modules.

5. Learning & Documentation Goals:

The code must be documented to explain why certain choices were made:
Explain the shift from local function calls to Remote Reasoning Engines.
Justify the use of UTC and Sovereign Regions (Belgium/Stockholm) for banking compliance.
Highlight the Security principle of Least Privilege (Analyst agents only see tools relevant to their domain).