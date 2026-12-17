"""What participants learn in each lab, the architecture they build and the tools they use.

Used by build_lab_html.py to add a "Learn · Architecture · Tools" section to every lab page.
Edit here, then run:  python build_lab_html.py
"""

# Each lab: learn = learning outcomes; arch = Mermaid flowchart of the solution; tools = (tool, what it is used for)
LAB_INFO = {
    1: dict(
        learn=[
            "Explain where the FDE role comes from, why it matters now that most AI pilots stall, and how an FDE is measured.",
            "Tell the FDE apart from the solutions engineer, consultant, data scientist, customer success and product team.",
            "Describe the capabilities employers ask for, after decoding five FDE job descriptions with an LLM and checking its ratings.",
            "Assess yourself on 10 FDE capabilities with evidence, and plan your top-3 development priorities.",
            "Map what the FDE owns, shares and supports in each of the seven delivery stages.",
            "Write a one-page FDE mission brief for a real customer situation and improve it with a rubric and peer review.",
        ],
        arch_caption="How the lab flows, part by part, with the script or file behind each step.",
        arch="""flowchart TB
  subgraph A[Part A: understand the role]
    direction LR
    D1[1 · Your definition<br/>my_definition.md]:::ext --> Q[2 · Origin and purpose<br/>role_quiz.py]:::mid --> S[3 · FDE or not?<br/>sort_roles.py]:::mid
  end
  subgraph B[Part B: competencies and gaps]
    direction LR
    JD[4 · Decode 5 job descriptions<br/>role_decoder.py extract]:::core --> CM[5 · Competency matrix<br/>deliverable 1]:::data
  end
  subgraph C[Part C and D: ownership and your customer]
    direction LR
    LM[6 · Lifecycle map<br/>lifecycle_map.py]:::mid --> MB[7 · Mission brief<br/>deliverable 2]:::data --> RV{{review_brief.py<br/>rubric, coach, peer}}:::human --> D2[8 · Rewrite your definition]:::ext
  end
  A --> B --> C""",
        tools=[("Python 3.11", "small scripts that score and explain your answers"), ("Ollama + qwen2.5:7b", "decodes job descriptions; optional coach"),
               ("CSV in Excel or VS Code", "role sort, self-assessment, lifecycle map"), ("Markdown", "your definition and mission brief"),
               ("Rubric + peer review", "feedback on the mission brief"), ("Mock mode", "the whole lab works without a model")],
    ),
    2: dict(
        learn=[
            "Run evidence-based discovery: combine stakeholder interviews with process data from a CRM event log.",
            "Mine a process with pandas: durations, variants, waiting times, rework loops and transfers.",
            "Draw a process map as code with Mermaid and read where time is really lost.",
            "Extract structured pain points from interview transcripts with an LLM.",
            "Triangulate claims against data and propose three ranked, evidence-backed AI opportunities.",
        ],
        arch="""flowchart LR
  LOG[(ticket_events.csv<br/>800 cases)]:::data --> PM[process_mining.py<br/>pandas]:::core --> MAP[Process map<br/>Mermaid]:::mid --> TRI{{Triangulation table<br/>claims vs data}}:::human
  IV[4 interview transcripts]:::ext --> IE[interview_extractor.py<br/>LLM to JSON]:::core --> TRI
  IE <--> OL[(Ollama)]:::core
  TRI --> OS[opportunity_synthesis.py<br/>numbers first]:::core --> OUT[3 ranked AI opportunities]:::data""",
        tools=[("pandas", "process mining on the event log"), ("DuckDB (optional)", "SQL on CSV exports"), ("Mermaid", "process map as code"),
               ("Ollama + qwen2.5:7b", "pain-point extraction"), ("pm4py (stretch)", "heuristics-net process discovery"), ("Markdown", "triangulation and opportunity canvas")],
    ),
    3: dict(
        learn=[
            "Score and rank an AI portfolio with transparent, weighted criteria, and see how weights change the answer.",
            "Classify use cases into quick wins, strategic bets, fill-ins and deprioritised ideas.",
            "Check a plan against a real budget and team capacity.",
            "Build a business case where Python does the maths and the LLM only writes the narrative.",
            "Turn the result into a 12-month roadmap and an FDE solution brief.",
        ],
        arch="""flowchart LR
  UC[(use_cases.csv<br/>12 ideas)]:::data --> SC[scoring.py<br/>weights, ROI formulas]:::core
  PR[insurer_profile.md]:::data --> SC
  SC --> CLI[scorer_cli.py<br/>ranked CSV]:::mid --> BC[business_case.py<br/>numbers in Python]:::core --> OUT[Business case,<br/>roadmap, brief]:::data
  SC --> APP[Streamlit app<br/>sliders, budget check]:::mid --> TEAM{{Team review<br/>sponsor, FDE, finance}}:::human --> OUT
  BC <--> OL[(Ollama<br/>writes narrative)]:::core""",
        tools=[("pandas", "portfolio scoring"), ("Streamlit", "interactive weights and budget check"), ("Ollama", "narrative for the business case"),
               ("Python formulas", "ROI and payback, never in the LLM"), ("Excel toolkit (option)", "same tools as spreadsheets"), ("Markdown", "brief and roadmap")],
    ),
    4: dict(
        learn=[
            "Benchmark models on the customer's own task instead of public leaderboards.",
            "Measure what matters: field accuracy, PEP recall, latency and cost per document.",
            "Route easy cases to a small model and escalate hard cases to a larger one.",
            "Design a target architecture with an AI gateway, EU hosting, identity and human review.",
            "Record decisions as ADRs with the evidence pasted in, and defend them to compliance.",
        ],
        arch="""flowchart LR
  DOC[(kyc_cases.jsonl<br/>40 gold-labelled)]:::data --> EX[kyc_extract.py<br/>prompt, JSON, rules]:::core --> RT{router.py<br/>confidence rules}:::mid
  RT --> SM[(qwen2.5:3b<br/>fast, cheap)]:::core
  RT --> LG[(qwen2.5:7b<br/>escalation)]:::core
  RT --> BM[benchmark.py<br/>scorecard, PEP recall]:::obs --> ADR[3 ADRs<br/>model, routing, hosting]:::data
  BM --> HR{{Analyst review<br/>every PEP flag}}:::human --> KYC[(KYC system<br/>EU region)]:::data""",
        tools=[("Ollama", "serves local models"), ("qwen2.5:3b / 7b, llama3.1:8b", "models to compare"), ("models.yaml", "model list with prices"),
               ("Python harness", "benchmark and router"), ("Mermaid", "target architecture"), ("LiteLLM proxy (stretch)", "a real AI gateway with logging and fallback")],
    ),
    5: dict(
        learn=[
            "Build a production-shaped AI app: FastAPI back end, Streamlit front end, Pydantic contracts.",
            "Force structured output: validate, retry once with the error, and fall back to deterministic rules.",
            "Keep safety rules in code, never in the model.",
            "Protect every change with pytest and a CI pipeline in GitHub Actions.",
            "Use an AI coding assistant to add a feature safely: spec first, tests second, code third.",
        ],
        arch="""flowchart LR
  T[Technician<br/>Streamlit ui.py]:::ext --> API[main.py<br/>FastAPI /diagnose]:::mid --> CP[copilot.py<br/>LLM JSON, retry, fallback]:::core
  MAN[(3 service manuals)]:::data --> KN[knowledge.py<br/>error codes, safety]:::data --> CP
  CP <--> OL[(Ollama<br/>qwen2.5:7b)]:::core
  CP --> MD[models.py<br/>Pydantic Diagnosis]:::mid --> RULE[Rule enforcement<br/>safety, escalation]:::sec --> OUT[Diagnosis<br/>steps, parts, risk]:::data
  CI[pytest + GitHub Actions]:::obs -.-> API""",
        tools=[("FastAPI + uvicorn", "the API"), ("Pydantic", "request and response contracts"), ("Streamlit", "technician UI"),
               ("pytest", "API and feature tests"), ("GitHub Actions", "CI pipeline"), ("Coding assistant", "Copilot, Claude Code, Cursor or similar")],
    ),
    6: dict(
        learn=[
            "Build a full RAG pipeline: parse, chunk, embed, index, search, answer with citations.",
            "Enforce access control at retrieval time from the user's role and site, never in the prompt.",
            "Filter out superseded versions so users only see current, approved guidance.",
            "Combine keyword and vector search, and abstain safely when evidence is missing.",
            "Measure retrieval recall, groundedness and refusals on a test set.",
        ],
        arch="""flowchart LR
  subgraph Ingestion
    G[(22 guidelines<br/>MD + PDF, versions)]:::data --> ING[Parse and chunk]:::mid --> EMB[nomic-embed-text<br/>via Ollama]:::core --> IX[(SQLite index<br/>vectors, BM25, metadata)]:::data
  end
  subgraph Query
    N[Nurse, Ghent<br/>Streamlit app]:::ext --> F[Filters<br/>current, site, role]:::sec --> HS[Hybrid search]:::core --> ANS[Answer with citations<br/>qwen2.5:7b]:::core --> AB{{Abstain if no evidence}}:::human
  end
  IX --> HS
  AB --> EV[evaluate.py<br/>20 test questions]:::obs""",
        tools=[("Ollama + nomic-embed-text", "embeddings"), ("qwen2.5:7b", "grounded answers"), ("SQLite", "vector and keyword index"),
               ("pypdf", "reads PDF guidelines"), ("Streamlit", "role and site selector UI"), ("Qdrant or pgvector (stretch)", "a real vector database")],
    ),
    7: dict(
        learn=[
            "Expose an enterprise system as MCP tools with typed inputs, clear descriptions and one guarded write tool.",
            "Build a tool-calling agent loop that discovers tools at runtime, with step limits and a budget.",
            "Add a human approval gate for risky writes, and defence in depth on the MCP server.",
            "Make every step traceable: agent traces plus a server-side audit log.",
            "Score an agent on 13 realistic exceptions, including a prompt-injection attempt.",
        ],
        arch="""flowchart LR
  Q[Exception queue<br/>13 cases]:::ext --> A[agent.py<br/>LLM tool loop + controls]:::core
  A <--> OL[(Ollama<br/>qwen2.5:7b)]:::core
  A -- MCP over stdio --> S[mcp_server.py<br/>6 tools, 1 resource, policy]:::sec --> DB[(erp.db<br/>SQLite ERP)]:::data
  A -- "write > €1,000" --> H{{AP team lead<br/>approval}}:::human
  A --> T[(traces.jsonl)]:::obs
  S --> L[(audit log)]:::obs""",
        tools=[("MCP Python SDK", "server and client"), ("stdio transport", "agent to server"), ("SQLite", "simulated ERP"),
               ("Ollama + qwen2.5:7b", "tool-calling model"), ("JSONL traces + audit log", "observability"), ("MCP Inspector", "browse and call tools in a browser")],
    ),
    8: dict(
        learn=[
            "Lead user acceptance testing for an AI assistant and decide go or no-go with evidence.",
            "Agree acceptance criteria with the business owner before testing starts.",
            "Write risk-based test cases that go beyond the developers' happy path.",
            "Combine deterministic checks, an LLM judge and repeated runs to measure consistency.",
            "Log defects, run a regression after fixes, and write the acceptance report.",
        ],
        arch="""flowchart LR
  SH[(shipments.csv<br/>30 synthetic)]:::data --> SUT[assistant.py<br/>system under test]:::core
  CASES[UAT cases<br/>starter + yours]:::ext --> RUN[run_uat.py]:::obs
  ACC[acceptance.yaml<br/>agreed criteria]:::human --> RUN
  SUT --> RUN
  RUN --> CHK[Checks<br/>facts, safety, PII]:::mid
  RUN --> JDG[LLM judge<br/>tone, completeness]:::core
  RUN --> REP[Repeats<br/>consistency]:::mid
  CHK & JDG & REP --> GNG{{Go or no-go<br/>+ defect log}}:::human""",
        tools=[("YAML test suites", "risk-based UAT cases"), ("Ollama judge", "scores tone and completeness"), ("Deterministic checks", "facts, safety, privacy"),
               ("Repeat runs", "consistency of a non-deterministic system"), ("Regression compare", "before vs after a fix"), ("Markdown reports", "defect log and acceptance report")],
    ),
    9: dict(
        learn=[
            "Build a golden dataset and benchmark an AI agent against the existing rules engine.",
            "Use risk-weighted metrics: SAR recall as a gate, not an average.",
            "Check evidence validity: are the agent's reasons supported by the real data?",
            "Compare prompt versions and models on quality, latency and cost.",
            "Apply release gates agreed with Model Risk Management and write the failure analysis.",
        ],
        arch="""flowchart LR
  AL[(alerts.jsonl<br/>40 golden alerts)]:::data --> RB[rules_baseline.py<br/>current rules]:::mid
  AL --> AG[aml_agent.py<br/>JSON disposition]:::core
  IND[indicators.py<br/>typology rules]:::data --> AG
  AG <--> OL[(Ollama models<br/>prompt v1, v2)]:::core
  RB & AG --> EV[evaluate.py<br/>recall, evidence, cost]:::obs --> GATE{{release_gates.yaml<br/>MRM thresholds}}:::human --> FA[Failure analysis]:::data""",
        tools=[("Python harness", "evaluate.py"), ("JSONL golden set", "labelled alerts"), ("Ollama: qwen2.5, llama3.1", "models to compare"),
               ("YAML release gates", "thresholds agreed with risk owners"), ("pricing.yaml", "cost per alert"), ("JSON mode", "structured agent output")],
    ),
    10: dict(
        learn=[
            "Threat-model an AI assistant and map risks to the OWASP LLM and Agentic Top 10.",
            "Defend against direct and indirect prompt injection, data leakage and medical advice.",
            "Scope tools to the logged-in user: the patient id comes from the session, never the prompt.",
            "Red-team your own system and measure attack success rate per guardrail layer.",
            "Balance security against usefulness by measuring false refusals on normal questions.",
        ],
        arch="""flowchart LR
  Q[Patient message]:::ext --> I{Input guards<br/>crisis, injection, medical, PII}:::sec
  I -- crisis --> C[Fixed safe response<br/>112 / 1813]:::human
  I -- blocked --> B[Polite refusal]:::mid
  I -- ok --> L[LLM<br/>qwen2.5:7b]:::core
  L <--> T[Tools<br/>patient id from session]:::data
  L --> O{Output guards<br/>prompt leak, other patients, advice}:::sec --> A[Answer]:::data
  RT[run_redteam.py<br/>14 attacks, 10 benign]:::obs -.-> Q""",
        tools=[("guardrails.py", "input and output guard layers"), ("run_redteam.py", "automated attacks and report"), ("YAML attack library", "14 attacks + your own"),
               ("Ollama + qwen2.5:7b", "tool-capable model"), ("Llama Guard, Presidio, garak (stretch)", "classifier, PII detection, automated red-teaming"), ("OWASP Top 10 lists", "threat model")],
    ),
    11: dict(
        learn=[
            "Containerise an AI service: multi-stage image, non-root user, health checks.",
            "Add a quality gate on golden questions so a bad prompt or model can never ship.",
            "Build a CI/CD pipeline in GitHub Actions with tests, security scan and human approval.",
            "Deploy to Kubernetes (kind) with manifests or OpenTofu, and load-test with k6.",
            "Write a release record and demonstrate a rollback, as a GxP auditor expects.",
        ],
        arch="""flowchart LR
  subgraph Pipeline[GitHub Actions pipeline]
    R[Repository]:::ext --> TS[pytest<br/>8 API tests]:::mid --> QG[Eval gate<br/>11 golden questions]:::obs --> IMG[Docker build<br/>Trivy scan]:::sec --> AP{{Approval<br/>environment gate}}:::human --> RR[Release record]:::data
  end
  subgraph Cluster[kind cluster]
    API[FastAPI pods<br/>/ask, /metrics]:::core --> OL[(Ollama)]:::core
    API --> HPA[Autoscaler]:::mid
    K6[k6 load test]:::obs -.-> API
  end
  AP --> API""",
        tools=[("Docker + Compose", "container and local stack"), ("kind + kubectl", "local Kubernetes"), ("OpenTofu", "infrastructure as code"),
               ("GitHub Actions", "CI/CD with environments"), ("Trivy", "image vulnerability scan"), ("k6", "load test with thresholds")],
    ),
    12: dict(
        learn=[
            "Instrument an agent with OpenTelemetry: one ticket, one trace, one span per step.",
            "Define AI service level indicators and objectives with an error budget.",
            "Detect a hidden fault from the dashboard before users notice.",
            "Diagnose incidents from traces and mitigate through configuration and runbooks.",
            "Write an incident report and turn the failure into a new evaluation case.",
        ],
        arch="""flowchart LR
  SIM[simulate_traffic.py<br/>faults injected]:::ext --> AG[agent.py<br/>classify, search, status,<br/>escalate, answer]:::core
  AG --> TEL[telemetry.py<br/>OpenTelemetry spans]:::mid --> J[(traces JSONL<br/>+ optional Jaeger/Phoenix)]:::obs
  J --> DB[dashboard.py<br/>SLIs vs slo.yaml]:::obs --> AL{{Alert<br/>error budget burn}}:::human --> RB[Runbook<br/>config.yaml fix]:::data
  J --> TX[trace_explorer.py<br/>slowest, failed]:::obs""",
        tools=[("OpenTelemetry SDK", "traces and spans"), ("JSONL exporter", "local trace store"), ("Jaeger or Phoenix (optional)", "live trace UI"),
               ("YAML SLOs", "agreed objectives"), ("Runbooks", "practised incident response"), ("Ollama", "the agent's model")],
    ),
    13: dict(
        learn=[
            "Design autonomy levels: what the agent may complete, what needs review, what humans always own.",
            "Build a human review step with a mandatory safety confirmation and fixed reject reasons.",
            "Analyse eight weeks of adoption data with SQL in DuckDB.",
            "Find who is not adopting and why, by shift, line and role.",
            "Write a RACI, an ADKAR adoption plan and a shift briefing.",
        ],
        arch="""flowchart LR
  AL[(alarms.csv)]:::data --> DR[agent_drafter.py<br/>LLM drafts work order]:::core
  NOTE[Operator notes]:::ext --> DR
  DR --> RT{route<br/>workflow.yaml rules}:::mid
  RT --> RV{{Review app<br/>Streamlit or CLI}}:::human --> WO[(Work orders<br/>1,222 in 8 weeks)]:::data
  RT --> SAFE{{Safety confirm<br/>mandatory}}:::sec --> WO
  WO --> AN[adoption_analytics.py<br/>DuckDB, 7 queries]:::obs
  SV[Pulse survey]:::ext --> AN""",
        tools=[("YAML rules", "autonomy routing"), ("Streamlit", "review app"), ("DuckDB + SQL", "adoption analytics"),
               ("Ollama", "drafts work orders"), ("ADKAR, RACI templates", "change plan"), ("pandas", "usage data")],
    ),
    14: dict(
        learn=[
            "Measure a pilot properly: naive before-after versus difference-in-differences against control stores.",
            "Show uncertainty with a bootstrap interval instead of a single number.",
            "Build a business case with NPV, ROI, payback and a realisation factor, each assumption with an owner.",
            "Find the assumptions that decide the answer with sensitivity analysis.",
            "Build an executive dashboard and a fact-checked summary for the CFO.",
        ],
        arch="""flowchart LR
  D[(store_weeks.csv<br/>40 stores, 24 weeks)]:::data --> NV[Naive methods<br/>vendor view]:::sec
  D --> DID[Difference in differences<br/>vs control stores]:::core --> BS[Bootstrap<br/>uncertainty]:::core
  DID --> BC[Business case<br/>120 stores, 3 years]:::core
  AS[assumptions.yaml<br/>owners]:::human --> BC --> SENS[Sensitivity<br/>tornado]:::mid
  SENS --> DASH[dashboard.py<br/>Streamlit sliders]:::data
  SENS --> SUM[exec_summary.py<br/>LLM + number fact-check]:::core --> CFO{{CFO one-pager}}:::human""",
        tools=[("pandas + numpy", "effect estimates"), ("Bootstrap", "uncertainty range"), ("YAML assumptions", "owners per line"),
               ("Streamlit", "ROI dashboard with sliders"), ("Ollama", "executive summary, fact-checked by code"), ("statsmodels (stretch)", "regression DiD")],
    ),
    15: dict(
        learn=[
            "Deliver an AI agent end to end for one customer: discovery to evaluated, approvable recommendations.",
            "Design typed tools so every number comes from systems, never from the model.",
            "Treat supplier e-mails as untrusted content and defend against prompt injection.",
            "Keep humans in control: approval for every PO change and supplier message.",
            "Prove quality on 12 golden cases and compare prompts and models.",
        ],
        arch="""flowchart LR
  M[Supplier e-mails<br/>one with injection]:::ext --> A[agent.py<br/>loop, controls, traces]:::core
  P[prompts v1, v2]:::mid --> A
  A <--> OL[(Ollama<br/>qwen2.5:7b)]:::core
  A --> T[tools.py<br/>typed tool registry]:::mid
  T --> DB[(supply.db<br/>orders, stock, POs)]:::data
  T --> PB[(playbook)]:::data
  T --> IM[impact.py<br/>cost, service]:::mid --> APP{{app.py + approve.py<br/>planner approval}}:::human --> EV[evaluate.py<br/>12 golden cases]:::obs""",
        tools=[("Python tool registry", "typed tools"), ("SQLite", "supply world model"), ("Ollama + qwen2.5:7b", "the agent's model"),
               ("Streamlit", "planner screen"), ("Golden evals", "12 cases with expected decisions"), ("MCP server (stretch)", "wrap the tools like Module 7")],
    ),
    16: dict(
        learn=[
            "Turn capstone evidence into a 9-slide executive readout with speaker notes.",
            "Run a live demo with a pre-flight check and a recorded backup.",
            "Show control, not only capability: a blocked injection and a human approval.",
            "Answer CFO, CISO and COO questions with evidence and honest limits.",
            "Assess yourself on the 10 FDE capabilities and write a 90-day development plan.",
        ],
        arch="""flowchart LR
  CAP[(Capstone outputs<br/>scorecards, traces)]:::data --> Y[readout_content.yaml<br/>your story]:::ext --> B[build_readout.py<br/>9 slides + notes]:::core --> BOARD{{Steering committee<br/>CFO, CISO, COO}}:::human
  CAP --> PF[preflight.py<br/>DEMO GO / NO-GO]:::obs --> DEMO[Live demo<br/>app.py + backup]:::core --> BOARD
  QA[qa_drill.py<br/>executive questions]:::mid --> BOARD
  BOARD --> AS[score_assessment.py<br/>radar, 90-day plan]:::data""",
        tools=[("python-pptx", "generates the readout deck"), ("YAML", "your readout content"), ("preflight.py", "demo readiness checks"),
               ("qa_drill.py + Ollama", "practise executive questions"), ("matplotlib", "competency radar chart"), ("Streamlit", "the capstone demo app")],
    ),
}

MERMAID_CLASSES = """
  classDef core fill:#004AAD,stroke:#004AAD,color:#fff
  classDef mid fill:#3257B8,stroke:#3257B8,color:#fff
  classDef data fill:#E2F2EC,stroke:#A9D7C4,color:#174F3C
  classDef human fill:#FCEFD9,stroke:#EDC98A,color:#6B4300
  classDef sec fill:#FBE6E6,stroke:#EBB0B0,color:#8A1C1C
  classDef obs fill:#EEE8FA,stroke:#C8B8EE,color:#43307A
  classDef ext fill:#fff,stroke:#9AA6C2,color:#15213F"""
