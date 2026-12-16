# FDE Labs: 16 hands-on labs for Forward Deployed Engineers

**Digital Union AI Academy · FDE – Enterprise AI Practitioner**

Sixteen practical labs that take you from customer discovery to a governed, evaluated, deployed AI agent and an executive readout. Every lab runs on your own laptop with **open-source tools** and **synthetic data**. The default model runs locally with Ollama, so the labs cost **€0**.

📖 **Step-by-step website:** https://aidigitalunion.github.io/fde-labs/ (the same guides as the README files, with architecture diagrams)

## Quick start

```bash
# 1. Get the labs
git clone https://github.com/aidigitalunion/fde-labs.git
cd fde-labs

# 2. Create a virtual environment and install the packages
python -m venv .venv
.venv\Scripts\Activate.ps1          # Windows PowerShell   (cmd.exe: .venv\Scripts\activate.bat)
# source .venv/bin/activate         # macOS / Linux
pip install -r requirements.txt

# 3. Choose a model: local Ollama (default, free)
ollama pull qwen2.5:7b
ollama pull nomic-embed-text

# 4. Check your setup, then open a lab
python check_setup.py
cd Module1_FDE_Role_Decoder_RFP_Analyser
```

No model yet? Run everything offline first with the built-in mock: set `LLM_PROVIDER=mock` (PowerShell: `$env:LLM_PROVIDER="mock"`, cmd: `set LLM_PROVIDER=mock`, macOS/Linux: `export LLM_PROVIDER=mock`). The full setup guide, including the API option for older laptops, is in **[00_LAB_SETUP.md](00_LAB_SETUP.md)**.

## The labs

| # | Lab | Industry | Time | Main tools |
|---|---|---|---|---|
| 1 | [FDE Role Decoder and Public-Sector RFP Analyser](Module1_FDE_Role_Decoder_RFP_Analyser/README.md) | Public sector | 75 minutes | Python 3.11, Ollama + qwen2.5:7b, pypdf, JSON schema + retry |
| 2 | [Telecom AI Discovery Assistant](Module2_Telecom_AI_Discovery_Assistant/README.md) | Telecom | 90 minutes | pandas, DuckDB, Mermaid, Ollama + qwen2.5:7b |
| 3 | [Insurance AI Use-Case Scorer and Transformation Roadmap](Module3_Insurance_AI_Use_Case_Scorer_and_Roadmap/README.md) | Insurance | 90 minutes | pandas, Streamlit, Ollama, Python formulas |
| 4 | [Banking KYC Model Benchmark and Architecture Designer](Module4_Banking_KYC_Model_Benchmark_and_Architecture/README.md) | Banking | 90 minutes | Ollama, qwen2.5:3b / 7b, llama3.1:8b, models.yaml, Python harness |
| 5 | [Energy Field-Service AI Copilot](Module5_Energy_Field_Service_AI_Copilot/README.md) | Energy | 120 minutes | FastAPI + uvicorn, Pydantic, Streamlit, pytest |
| 6 | [Healthcare Clinical Guideline RAG Assistant](Module6_Healthcare_Clinical_Guideline_RAG_Assistant/README.md) | Healthcare | 120 minutes | Ollama + nomic-embed-text, qwen2.5:7b, SQLite, pypdf |
| 7 | [Finance Invoice-Matching Agent with MCP](Module7_Finance_Invoice_Matching_Agent_with_MCP/README.md) | Finance shared services | 120 minutes | MCP Python SDK, stdio transport, SQLite, Ollama + qwen2.5:7b |
| 8 | [Logistics AI Assistant Validation and UAT Kit](Module8_Logistics_AI_Assistant_Validation_and_UAT_Kit/README.md) | Logistics | 120 minutes | YAML test suites, Ollama judge, Deterministic checks, Repeat runs |
| 9 | [Banking AML Agent Evaluation and Quality Benchmark](Module9_Banking_AML_Agent_Evaluation_and_Quality_Benchmark/README.md) | Banking | 120 minutes | Python harness, JSONL golden set, Ollama: qwen2.5, llama3.1, YAML release gates |
| 10 | [Secure Patient Assistant — Guardrails and Red-Teaming](Module10_Secure_Patient_Assistant_Guardrails_and_Red_Teaming/README.md) | Healthcare | 120 minutes | guardrails.py, run_redteam.py, YAML attack library, Ollama + qwen2.5:7b |
| 11 | [Pharmaceutical Knowledge Assistant Deployment Pipeline](Module11_Pharmaceutical_Knowledge_Assistant_Deployment_Pipeline/README.md) | Pharma (GxP) | 150 minutes | Docker + Compose, kind + kubectl, OpenTofu, GitHub Actions |
| 12 | [IT Service Desk Agent — Observability and Incident Management](Module12_IT_Service_Desk_Agent_Observability_and_Incident_Management/README.md) | IT services | 120 minutes | OpenTelemetry SDK, JSONL exporter, Jaeger or Phoenix, YAML SLOs |
| 13 | [Manufacturing Human-Agent Workflow and Adoption Kit](Module13_Manufacturing_Human_Agent_Workflow_and_Adoption_Kit/README.md) | Manufacturing | 120 minutes | YAML rules, Streamlit, DuckDB + SQL, Ollama |
| 14 | [Retail AI Business Value and ROI Dashboard](Module14_Retail_AI_Business_Value_and_ROI_Dashboard/README.md) | Retail | 120 minutes | pandas + numpy, Bootstrap, YAML assumptions, Streamlit |
| 15 | [Intelligent Supply Chain Exception Agent](Module15_Capstone_Intelligent_Supply_Chain_Exception_Agent/README.md) | Supply chain | 1 day (6–7 hours) | Python tool registry, SQLite, Ollama + qwen2.5:7b, Streamlit |
| 16 | [Executive Readout, Live Demo and Competency Assessment](Module16_Executive_Readout_Live_Demo_and_Competency_Assessment/README.md) | cross-industry (uses your Module 15 capstone) | 1 day | python-pptx, YAML, preflight.py, qa_drill.py + Ollama |

Each lab folder contains a `README.md` with the steps, the code, synthetic data, templates and a `check_lab.py` self-check:

```bash
cd Module7_Finance_Invoice_Matching_Agent_with_MCP
python check_lab.py
```

## How the labs connect

Each lab hands an artefact to the next. Together they build one enterprise AI solution:

```mermaid
flowchart LR
  M1[1 Role and mission] --> M2[2 Discovery] --> M3[3 Scoping and value] --> M4[4 Architecture and models]
  M4 --> M5[5 AI app] --> M6[6 RAG] --> M7[7 Agents and MCP] --> M8[8 UAT]
  M8 --> M9[9 Evaluation] --> M10[10 Security] --> M11[11 CI/CD and deploy] --> M12[12 Operations]
  M12 --> M13[13 Adoption] --> M14[14 Value and ROI] --> M15[15 Capstone] --> M16[16 Executive readout]
```

## Model options

| Option | Cost | Set |
|---|---|---|
| Local Ollama (default) | €0 | nothing, or `LLM_MODEL=qwen2.5:7b` |
| Any OpenAI-compatible API (OpenRouter, Groq, Mistral, a LiteLLM proxy) | cents per lab | `LLM_PROVIDER=openai`, `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` |
| Offline mock | €0 | `LLM_PROVIDER=mock` |

Never commit API keys. Put them in environment variables; `.env` files are ignored by Git.

## Repository layout

```
fde-labs/
├── 00_LAB_SETUP.md          setup guide (do this once)
├── requirements.txt         packages for all labs
├── check_setup.py           checks Python, packages and your model
├── common/                  shared LLM client (Ollama, OpenAI-compatible, mock)
├── Module1_… Module16_…     one folder per lab
├── run_all_checks.py        instructors: runs every lab's self-check
├── build_lab_html.py        builds the website (docs/) from the READMEs
├── lab_info.py              learning outcomes, architecture and tools per lab
└── docs/                    the website, served by GitHub Pages
```

## For instructors

- `python run_all_checks.py` runs all sixteen self-checks offline. The GitHub Actions workflow does the same on Windows, macOS and Linux for every push.
- Module 8 contains an `instructor/` answer key. Remove it from the participant copy, or ask participants not to open it before Step 5.
- Module 11, Step 6, asks participants to copy that module folder into their **own** repository, so its pipeline runs at the repository root.
- After editing a README or `lab_info.py`, rebuild the website with `python build_lab_html.py --out docs` and push.

## Notice

All companies, people and data in these labs are fictional and synthetic. Regulatory references are for orientation only, not legal advice.
