# FDE Labs: setup guide (do this once, about 30 minutes)

**Digital Union AI Academy · FDE – Enterprise AI Practitioner**

Every lab runs on your own laptop with **open-source tools**. You can choose one of three ways to run the AI model:

| Option | Cost | Needs | Use when |
|---|---|---|---|
| **A. Local (recommended)**: Ollama with open-weight models | €0 | 16 GB RAM, ~10 GB disk | Default for the course |
| **B. Cheap API**: any OpenAI-compatible provider (OpenRouter, Groq, Mistral, Together, or a LiteLLM proxy your instructor provides) | ~€1–3 per student for all labs | Internet + API key | Older or 8 GB laptops |
| **C. Mock**: built-in offline stand-in | €0 | Nothing | Checking your setup and running tests; answers are not intelligent |

You can switch between them at any time with environment variables. No code changes are needed.

---

## Step 1: Install the basics

1. **Python 3.10 or newer** from python.org. On Windows, tick "Add Python to PATH" during installation.
2. **Git** from git-scm.com.
3. **VS Code** (recommended) from code.visualstudio.com, with the Python extension.
4. **Docker Desktop** (needed for Module 11; optional for the stretch goals of other modules). Windows users: enable WSL 2 when asked.

Check it worked. Open a terminal (Windows: PowerShell) and run:

```bash
python --version      # should print Python 3.10 or higher
git --version
```

## Step 2: Get the labs, create a virtual environment and install the packages

Clone the lab repository from GitHub (or download it as a ZIP from the green **Code** button and unzip it):

```bash
git clone https://github.com/aidigitalunion/fde-labs.git
cd fde-labs
```

Every lab is a folder `ModuleN_<Case>` inside this repository. Stay in the repository folder and run:

```bash
# Windows (PowerShell)
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# macOS / Linux
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

✅ **Checkpoint:** your prompt now starts with `(.venv)`. Activate the environment every time you open a new terminal.

> Windows: if PowerShell blocks the activation script, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.

## Step 3: Choose your model option

### Option A: Ollama (local, free)

1. Install Ollama from **ollama.com/download** and start it (it runs in the background).
2. Download a chat model with tool calling and an embedding model:

```bash
ollama pull qwen2.5:7b          # ~4.7 GB, good at JSON and tool calling
ollama pull nomic-embed-text    # ~0.3 GB, embeddings for RAG labs
```

On a slower or 8 GB laptop, use a smaller model: `ollama pull qwen2.5:3b`, then set `LLM_MODEL=qwen2.5:3b`. Other good choices are `llama3.1:8b`, `mistral` and `gemma3`. Check ollama.com/library for the current tags.

3. Test it: `ollama run qwen2.5:7b "Say hello in Dutch"`

No environment variables are needed; Ollama is the default.

### Setting variables: PowerShell, Command Prompt or macOS/Linux

The labs read their settings from environment variables. The syntax depends on your terminal:

| Terminal | Prompt looks like | Set a variable | Make it permanent |
|---|---|---|---|
| Windows PowerShell | `PS C:\...>` | `$env:LLM_MODEL="qwen2.5:7b"` | `setx LLM_MODEL "qwen2.5:7b"` (new window) |
| Windows Command Prompt (cmd) | `C:\...>` | `set LLM_MODEL=qwen2.5:7b` (no quotes, no spaces) | `setx LLM_MODEL qwen2.5:7b` (new window) |
| macOS / Linux | `$` | `export LLM_MODEL=qwen2.5:7b` | add the line to `~/.zshrc` or `~/.bashrc` |

The examples in the labs use PowerShell or bash. In Command Prompt, translate `$env:NAME="value"` to `set NAME=value`.

### Option B: cheap OpenAI-compatible API

Set these variables, using the values from your provider or instructor:

```bash
# Windows (PowerShell)
$env:LLM_PROVIDER="openai"; $env:LLM_BASE_URL="https://<provider>/v1"; $env:LLM_API_KEY="<your key>"; $env:LLM_MODEL="<model name>"
# macOS / Linux
export LLM_PROVIDER=openai LLM_BASE_URL=https://<provider>/v1 LLM_API_KEY=<your key> LLM_MODEL=<model name>
```

Choose a small, inexpensive model that supports tool calling and JSON output. Never commit API keys to Git.

### Option C: mock (offline check only)

```bash
$env:LLM_PROVIDER="mock"      # Windows
export LLM_PROVIDER=mock      # macOS / Linux
```

## Step 4: Run the setup check

```bash
python check_setup.py
```

✅ **Checkpoint:** every line shows `[OK]` and the last line says "you are ready for the labs".

## How every lab is organised

```
ModuleN_<Case_Name>/
  README.md        ← the step-by-step student guide (start here)
  data/            ← synthetic data (no real customer or personal data, ever)
  *.py             ← working code you run, read and extend
  templates/       ← deliverable templates (where used)
  check_lab.py     ← self-check: proves your lab runs end to end
```

Each guide shows these markers:

- ▶ **Do**: an instruction
- 💻 a command to run
- 👀 what you should see
- ✅ **Checkpoint**: confirm before moving on
- 🧠 **Think**: a question to discuss with your pair
- 🚀 **Stretch**: an optional challenge for fast finishers

## Troubleshooting

| Problem | Fix |
|---|---|
| `Cannot reach http://localhost:11434` | Start Ollama (open the app, or run `ollama serve`) |
| `model "qwen2.5:7b" not found` | `ollama pull qwen2.5:7b`, or set `LLM_MODEL` to a model shown by `ollama list` |
| `The filename, directory name, or volume label syntax is incorrect` | You typed PowerShell syntax in Command Prompt: use `set LLM_MODEL=...` (see the table in Step 3) |
| Very slow answers | Use `qwen2.5:3b`, close other apps, or switch to Option B |
| `ModuleNotFoundError` | Activate `.venv` and run `pip install -r requirements.txt` |
| Tool calling returns no tool call | Use a tool-capable model (qwen2.5, llama3.1, mistral) |
| JSON errors | Small models sometimes break JSON. The labs retry automatically; if it keeps failing, use a bigger model |

## Lab overview

| Module | Lab | Time |
|---|---|---|
| 1 | FDE Role Decoder and Public-Sector RFP Analyser | 75 min |
| 2 | Telecom AI Discovery Assistant | 90 min |
| 3 | Insurance AI Use-Case Scorer and Transformation Roadmap | 90 min |
| 4 | Banking KYC Model Benchmark and Architecture Designer | 90 min |
| 5 | Energy Field-Service AI Copilot | 120 min |
| 6 | Healthcare Clinical Guideline RAG Assistant | 120 min |
| 7 | Finance Invoice-Matching Agent with MCP | 120 min |
| 8 | Logistics AI Assistant Validation and UAT Kit | 120 min |
| 9 | Banking AML Agent Evaluation and Quality Benchmark | 120 min |
| 10 | Secure Patient Assistant: Guardrails and Red-Teaming | 120 min |
| 11 | Pharmaceutical Knowledge Assistant Deployment Pipeline | 150 min |
| 12 | IT Service Desk Agent Observability and Incident Management | 120 min |
| 13 | Manufacturing Human-Agent Workflow and Adoption Kit | 120 min |
| 14 | Retail AI Business Value and ROI Dashboard | 120 min |
| 15 | Capstone: Intelligent Supply Chain Exception Agent | 1 day |
| 16 | Executive Readout, Live Demo and Competency Assessment | 1 day |

Instructors: `python run_all_checks.py` runs every lab's self-check offline (about 2 minutes).
