# Documentation Index: Where to Find What You Need

This file helps you navigate all the documentation for BankOps Investigator.

---

## Quick Navigation

### 🎯 "What is this project and where do I start?"
→ **[LEARNING_GUIDE.md](LEARNING_GUIDE.md)** (Sections 1-3)
- What BankOps Investigator does
- The big picture architecture
- The five core design pillars

### 🤔 "Why were these decisions made?"
→ **[DESIGN_DECISIONS.md](DESIGN_DECISIONS.md)**
- 10 deep-dives into architectural decisions
- Problems each decision solves
- Learning benefits of each approach

### 💻 "How does each file work?"
→ **[FILE_BY_FILE.md](FILE_BY_FILE.md)**
- Line-by-line walkthroughs
- Code examples from actual files
- Connections to overall architecture

### 📋 "I need a quick reference"
→ **[QUICK_REFERENCE.md](QUICK_REFERENCE.md)**
- Visual diagrams
- Command reference
- Decision matrices
- Troubleshooting

### 📖 "Tell me what was done and why"
→ **[WHAT_WAS_DONE.md](WHAT_WAS_DONE.md)**
- Summary of all documentation created
- Why this approach was taken
- The documentation stack explanation

### 🔍 "Where do I find specific information?"
→ **This file** (keep reading)

---

## By Learning Level

### 🌱 Complete Beginner
You've never seen agentic AI or cloud infrastructure before.

**Recommended Path**:
1. Read [LEARNING_GUIDE.md](LEARNING_GUIDE.md) - Sections 1-3 (15 min)
2. Run `python3 main.py` to see it work (2 min)
3. Skim [QUICK_REFERENCE.md](QUICK_REFERENCE.md) - Diagrams section (10 min)
4. Read [DESIGN_DECISIONS.md](DESIGN_DECISIONS.md) - Sections 1-5 (20 min)
5. Pick one file from [FILE_BY_FILE.md](FILE_BY_FILE.md) and read the full section (15 min)

**Total Time**: ~1 hour
**Outcomes**: Understand what the project does, why it's structured this way, and how to run it locally.

---

### 📚 Intermediate Developer
You know Python, have used APIs, but new to agentic AI.

**Recommended Path**:
1. Skim [LEARNING_GUIDE.md](LEARNING_GUIDE.md) - Entire document (20 min)
2. Read [DESIGN_DECISIONS.md](DESIGN_DECISIONS.md) - Full document (30 min)
3. Read [FILE_BY_FILE.md](FILE_BY_FILE.md) - Agent files section (20 min)
4. Run tests: `python3 -m unittest discover -s tests` (5 min)
5. Modify a knowledge file and re-run tests (10 min)

**Total Time**: ~1.5 hours
**Outcomes**: Understand the architecture, trace code logic, see how agents work, verify behavior with tests.

---

### 🚀 Advanced / Cloud Expert
You know ML, cloud infrastructure, but new to this specific codebase.

**Recommended Path**:
1. Read [QUICK_REFERENCE.md](QUICK_REFERENCE.md) - Architecture section (10 min)
2. Read [DESIGN_DECISIONS.md](DESIGN_DECISIONS.md) - Sections 3, 6, 9 (15 min)
3. Read [FILE_BY_FILE.md](FILE_BY_FILE.md) - Deployment and Terraform sections (15 min)
4. Review actual code files in parallel (30 min)
5. Plan cloud deployment and identify extension points (20 min)

**Total Time**: ~1.5 hours
**Outcomes**: Understand deployment patterns, identify extension points, ready to contribute or deploy.

---

### 👨‍🏫 Instructor / Trainer
You're using this to teach others about agentic AI.

**Recommended Path**:
1. Read entire [LEARNING_GUIDE.md](LEARNING_GUIDE.md) (30 min)
2. Read entire [DESIGN_DECISIONS.md](DESIGN_DECISIONS.md) (40 min)
3. Read [WHAT_WAS_DONE.md](WHAT_WAS_DONE.md) - Teaching philosophy (20 min)
4. Run through all local exercises (30 min)
5. Plan lessons/modules based on sections (30 min)

**Total Time**: ~2.5 hours
**Outcomes**: Full understanding of project pedagogy, ready to teach or adapt materials.

---

## By Topic

### 🏗️ Architecture & Design

| Topic | Document | Section |
|-------|----------|---------|
| Multi-agent pattern | DESIGN_DECISIONS.md | Section 1 |
| Supervisor routing | FILE_BY_FILE.md | supervisor.py |
| Specialist agents | FILE_BY_FILE.md | incident_analyst.py, security_analyst.py |
| System overview | LEARNING_GUIDE.md | "The Big Picture" |
| Design principles | DESIGN_DECISIONS.md | All 10 sections |
| Architecture diagram | QUICK_REFERENCE.md | System Architecture Diagram |

### 🔧 Technical Implementation

| Topic | Document | Section |
|-------|----------|---------|
| Blueprint lifecycle | DESIGN_DECISIONS.md | Section 2 + AGENTS.md |
| Tool declarations (MCP) | DESIGN_DECISIONS.md | Section 4 + FILE_BY_FILE.md |
| Dual-mode design | DESIGN_DECISIONS.md | Section 2 + FILE_BY_FILE.md (tools) |
| Configuration system | FILE_BY_FILE.md | config.py |
| Mock data | FILE_BY_FILE.md | log_tool.py |
| Vector search | DESIGN_DECISIONS.md | Section 3 + FILE_BY_FILE.md |
| Deployment | FILE_BY_FILE.md | Deployment section + QUICK_REFERENCE.md |

### 📚 Knowledge & Learning

| Topic | Document | Section |
|-------|----------|---------|
| Learning objectives | AGENTS.md | Key Learning Objectives |
| Learning path | LEARNING_GUIDE.md | Learning Path Recommended |
| Key concepts | LEARNING_GUIDE.md | Key Reference section |
| Extension points | AGENTS.md | Common Extension Points |
| Q&A | LEARNING_GUIDE.md | Quick Q&A |

### ☁️ Cloud & Infrastructure

| Topic | Document | Section |
|-------|----------|---------|
| BigQuery setup | terraform/main.tf | (code) |
| Vertex AI deployment | DESIGN_DECISIONS.md | Section 9 + FILE_BY_FILE.md |
| Terraform resources | FILE_BY_FILE.md | Infrastructure Layer |
| IaC rationale | DESIGN_DECISIONS.md | Section 6 |
| Deployment workflow | QUICK_REFERENCE.md | Deployment Flow |

### 🔒 Compliance & Security

| Topic | Document | Section |
|-------|----------|---------|
| Least privilege | DESIGN_DECISIONS.md | Section 7 + FILE_BY_FILE.md |
| UTC & regions | DESIGN_DECISIONS.md | Section 8 |
| Banking compliance | LEARNING_GUIDE.md | Key Takeaways |
| Dry-run actions | FILE_BY_FILE.md | actor.py + actions.py |

### 🧪 Testing & Development

| Topic | Document | Section |
|-------|----------|---------|
| Local development | AGENTS.md | Critical Developer Workflows |
| Running tests | LEARNING_GUIDE.md | Phase 2 |
| Test coverage | FILE_BY_FILE.md | Testing Layer |
| Mock mode | FILE_BY_FILE.md | tools sections |

### 📦 Deployment & Operations

| Topic | Document | Section |
|-------|----------|---------|
| Local setup | LEARNING_GUIDE.md | Phase 1-2 |
| Cloud setup | LEARNING_GUIDE.md | Phase 3-4 |
| Knowledge loading | FILE_BY_FILE.md | load_knowledge.py |
| Agent deployment | FILE_BY_FILE.md | deploy_analyst.py, deploy_agents.py |
| Commands | QUICK_REFERENCE.md | Quick Command Reference |

---

## Document Purposes

### AGENTS.md
**Purpose**: Reference guide for developers and AI agents
**Format**: Structured sections with code examples
**Best for**: 
- Quick lookups during development
- Understanding patterns and conventions
- Extension points
- Common workflows

**Key Sections**:
- Architecture Overview
- Design Decisions
- File-by-File Patterns
- Critical Developer Workflows
- Common Extension Points

---

### DESIGN_DECISIONS.md
**Purpose**: Deep educational explanation of "why"
**Format**: Problem → Solution → Learning Benefit
**Best for**:
- Understanding architectural philosophy
- Learning enterprise AI patterns
- Explaining choices to others
- Building confidence in design

**Key Sections**:
- 10 major decisions (each with full explanation)
- Each includes problem, solution, why it matters
- Learning benefit summarized

---

### FILE_BY_FILE.md
**Purpose**: Complete code walkthrough
**Format**: File → Purpose → Code snippets → Explanation
**Best for**:
- Understanding actual implementation
- Seeing how patterns are applied
- Tracing data flow
- Debugging issues

**Key Sections**:
- Every significant file
- Code snippets with inline explanation
- Connection to broader architecture
- Data flow examples

---

### LEARNING_GUIDE.md
**Purpose**: Structured learning path
**Format**: Conceptual → Practical → Progressive
**Best for**:
- Getting oriented to the project
- Understanding the "big picture"
- Learning in structured phases
- Finding answers to common questions

**Key Sections**:
- What/Why/How this project
- Core principles and pillars
- Data flow examples
- 5-phase learning path
- Q&A section

---

### QUICK_REFERENCE.md
**Purpose**: Visual reference guide
**Format**: Diagrams, matrices, checklists
**Best for**:
- Quick lookups during work
- Understanding flow at a glance
- Command reference
- Troubleshooting

**Key Sections**:
- Architecture diagrams
- Lifecycle visualizations
- Command reference
- Decision matrices
- Troubleshooting guide

---

### WHAT_WAS_DONE.md
**Purpose**: Meta-documentation (documentation about documentation)
**Format**: Explanation of approach and rationale
**Best for**:
- Understanding why these docs exist
- Teaching methodology
- Contributing new documentation
- Understanding the learning stack

**Key Sections**:
- What was created and why
- Multi-layer documentation philosophy
- Teaching principles
- Question index
- Final thoughts

---

## Cross-References

### From DESIGN_DECISIONS.md, I want code examples
→ Go to **FILE_BY_FILE.md** for the same file

### From FILE_BY_FILE.md, I want to understand the "why"
→ Go to **DESIGN_DECISIONS.md** for the same section

### From LEARNING_GUIDE.md, I want quick answers
→ Go to **QUICK_REFERENCE.md** or **AGENTS.md**

### From QUICK_REFERENCE.md, I want detailed explanation
→ Go to **DESIGN_DECISIONS.md** or **FILE_BY_FILE.md**

### From AGENTS.md, I want full walkthrough
→ Go to **FILE_BY_FILE.md** for the same file

### I want visual diagrams
→ Go to **QUICK_REFERENCE.md**

### I want conceptual understanding
→ Go to **LEARNING_GUIDE.md** or **DESIGN_DECISIONS.md**

### I want implementation details
→ Go to **FILE_BY_FILE.md**

### I want commands to run
→ Go to **QUICK_REFERENCE.md** or **AGENTS.md**

### I want to understand teaching approach
→ Go to **WHAT_WAS_DONE.md** or **LEARNING_GUIDE.md**

---

## Reading Strategies

### 🚀 "I just want to get it running"
1. Read: [LEARNING_GUIDE.md](LEARNING_GUIDE.md) Sections 1-3 (10 min)
2. Run: `python3 main.py` (2 min)
3. Run: `python3 -m unittest discover -s tests` (1 min)
4. Done! It works locally.

**Total Time**: ~15 minutes

---

### 🧠 "I want to deeply understand this"
1. Read: [LEARNING_GUIDE.md](LEARNING_GUIDE.md) - Full (30 min)
2. Read: [DESIGN_DECISIONS.md](DESIGN_DECISIONS.md) - Full (40 min)
3. Read: [FILE_BY_FILE.md](FILE_BY_FILE.md) - Full (60 min)
4. Code review: Read actual code files (60 min)
5. Hands-on: Modify and test (30 min)

**Total Time**: ~220 minutes (~3.5 hours)

---

### 🎓 "I'm teaching this to others"
1. Read: [WHAT_WAS_DONE.md](WHAT_WAS_DONE.md) - Full (20 min)
2. Read: [LEARNING_GUIDE.md](LEARNING_GUIDE.md) - Full (30 min)
3. Read: [DESIGN_DECISIONS.md](DESIGN_DECISIONS.md) - Full (40 min)
4. Prepare: Create curriculum from learning paths (30 min)
5. Test: Run through exercises (30 min)

**Total Time**: ~150 minutes (~2.5 hours)

---

### ⚡ "I need a specific answer fast"
Use this matrix to find the right doc:

| I want to know... | Document | Section |
|---|---|---|
| How does X work? | FILE_BY_FILE.md | [filename].py |
| Why did they choose Y? | DESIGN_DECISIONS.md | [decision name] |
| How do I do Z? | AGENTS.md | Critical Developer Workflows |
| What commands? | QUICK_REFERENCE.md | Quick Command Reference |
| Is there an example? | LEARNING_GUIDE.md | How Data Flows |
| Quick overview? | QUICK_REFERENCE.md | System Architecture Diagram |
| I'm stuck... | QUICK_REFERENCE.md | Troubleshooting |

---

## Document Quality Guarantees

✅ **Accuracy**: All code examples are from actual files
✅ **Completeness**: Covers all files and major concepts
✅ **Clarity**: Written for beginners and experts
✅ **Actionability**: Every section has takeaways
✅ **Navigation**: Cross-linked and indexed
✅ **Verify-ability**: Can run demo to verify claims
✅ **Teachability**: Designed as learning material
✅ **Maintenance**: Documents reference each other

---

## Contributing to Documentation

When you add a new feature:

1. **Update AGENTS.md**: Add to relevant section (Architecture, Patterns, Extension Points)
2. **Update DESIGN_DECISIONS.md**: If new pattern, add new section
3. **Update FILE_BY_FILE.md**: Add full file walkthrough
4. **Update LEARNING_GUIDE.md**: If affects learning path, update phases
5. **Update QUICK_REFERENCE.md**: Add command, diagram, or troubleshooting entry
6. **Add to this INDEX**: Update cross-reference matrix

---

## FAQ About These Docs

**Q: Why so much documentation?**
A: This project is meant to teach. Thorough documentation is how you learn.

**Q: Which should I read first?**
A: [LEARNING_GUIDE.md](LEARNING_GUIDE.md). It's designed as an entry point.

**Q: Can I skip some sections?**
A: Yes, follow the recommended paths by learning level.

**Q: Why are there diagrams in QUICK_REFERENCE.md?**
A: Visual learners need visual explanations. Different minds work differently.

**Q: Can I contribute to the docs?**
A: Yes! Keep the structure and style consistent.

**Q: Are these docs auto-generated?**
A: No, they're hand-written. That's why they're thorough.

**Q: What if I find an error?**
A: It's a bug in the docs. File an issue or fix it.

**Q: Can I use these docs to teach others?**
A: Yes! That's exactly what they're for.

---

## Summary

You have **5 complementary documentation files** plus this index:

1. **AGENTS.md** - Reference guide
2. **DESIGN_DECISIONS.md** - Educational deep-dives
3. **FILE_BY_FILE.md** - Code walkthroughs
4. **LEARNING_GUIDE.md** - Structured learning path
5. **QUICK_REFERENCE.md** - Visual/command reference
6. **WHAT_WAS_DONE.md** - Meta-documentation
7. **This INDEX** - Navigation guide

**Start here**: Choose your learning level and follow the recommended path.

**Get unstuck**: Use this index to find what you need.

**Teach others**: Use LEARNING_GUIDE.md as curriculum.

**Contribute**: Follow the contribution guidelines.

Happy learning! 🚀


