# DARC — Disaster Autonomous Response Coordinator

A scalable 7-agent AI system to automatically coordinate disaster response using:

- **Neuro-SAN** — Cognizant AI Lab's multi-agent AI framework for intelligent orchestration
- **Mistral** — LLM backbone for all 7 agents via LangChain `ChatMistralAI` (`MISTRAL_API_KEY`)
- **Open-Meteo** — Live weather data (no API key required)
- **OpenStreetMap Nominatim** — Real-time geocoding (no API key required)
- **Pure Python** — Deterministic NDMA-based impact calculations

Replaces a long manual coordination workflow with an **automated Neuro-SAN pipeline** (typical wall-clock time: a few minutes, depending on Mistral API latency, rate limits, and network conditions).

## Demo

**Video walkthrough:** [DARC demo on YouTube](https://youtu.be/-TsOK3Qik0w)

---

## ⚙️ Getting Started

### 1) Clone this repo

```bash
git clone https://github.com/your-username/DARC-Project.git
cd DARC-Project
```

### 2) Python environment

```bash
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Linux/macOS
pip install -r requirements.txt
```

### 3) Environment configuration

```bash
cp .env.example .env
```

Edit `.env` and add your Mistral API key from [Mistral AI Console](https://console.mistral.ai/):

```
MISTRAL_API_KEY=your_mistral_api_key_here
AGENT_MANIFEST_FILE=registries/manifest.hocon
```

---

## ✨ What it does

**Input:** A plain-text disaster description
```
Flood in Guwahati, Assam
```

**Output:** A complete disaster response package in one run, including:

- Severity classification and activation tier (DDMA / SDMA / NDMA)
- Live weather conditions and geographic risk profile
- Affected population estimates and resource requirements
- Time-phased NDMA-compliant action plan
- 3 ready-to-send communications (Public / NGO / Government)
- Quality score /60 with deployment recommendation

---

## 🗂 Repo Layout

```
DARC/
├── .env.example                  # Environment configuration template
├── coded_tools/                  # Custom CodedTools for agents
│   └── darc/
│       ├── weather_tool.py       # Live weather via Open-Meteo API
│       ├── geocoding_tool.py     # Location context via OpenStreetMap
│       ├── severity_calculator_tool.py  # NDMA-based impact calculations
│       └── report_saver_tool.py  # ReportSaverTool — archives prompt + report under run_archive/
├── registries/                   # Neuro-SAN agent definitions (HOCON)
│   ├── manifest.hocon            # Registry of served agent networks
│   └── darc.hocon                # 7 agents + coded tools definition
├── docs/
│   ├── sample_outputs/           # Example generated reports
│   └── test_queries/             # Example prompts for the client
├── summary/
│   ├── architecture.md           # System architecture and agent diagram
│   └── summary.md                # Project summary
├── logs/
│   └── .gitkeep                  # Runtime logs land here locally (gitignored)
├── start_server.bat              # One-click server start (Windows)
├── requirements.txt
└── README.md
```

---

## 🧠 Architecture

```
User Input: "Flood in Guwahati, Assam"
         │
         ▼
┌─────────────────────┐
│  DARC COORDINATOR   │  ← Agent 1 — Orchestrator
└─────────────────────┘
         │
    ┌────┴────┬──────────┬──────────┬──────────┬──────────┐
    ▼         ▼          ▼          ▼          ▼          ▼
┌───────┐ ┌───────┐  ┌───────┐  ┌───────┐  ┌───────┐  ┌───────┐
│Alert  │ │Sit.   │  │Impact │  │Resp.  │  │Comms  │  │Eval.  │
│Valida-│ │Analyst│  │Estima-│  │Planner│  │Officer│  │(QA)   │
│  tor  │ │       │  │  tor  │  │       │  │       │  │       │
└───────┘ └───┬───┘  └───┬───┘  └───────┘  └───────┘  └───────┘
Agent 2       │ Agent 3  │ Agent 4   Agent 5   Agent 6   Agent 7
              │          │
         ┌────┴────┐  ┌──┴──────────────┐
         │ Weather │  │ Severity        │
         │  Tool   │  │ Calculator Tool │
         └─────────┘  └─────────────────┘
         ┌─────────┐
         │Geocoding│
         │  Tool   │
         └─────────┘
```

### Key Components

**Neuro-SAN AI Agents** (`registries/darc.hocon`) — 7 specialized agents:

| # | Agent | Role |
|---|-------|------|
| 1 | `darc_coordinator` | Orchestrates pipeline, compiles final report |
| 2 | `alert_validator` | Classifies disaster type, severity, activation tier |
| 3 | `situation_analyst` | Fetches live weather + geographic context |
| 4 | `impact_estimator` | Calculates affected population + resource needs |
| 5 | `response_planner` | Creates time-phased NDMA-compliant action plan |
| 6 | `communications_officer` | Drafts 3 audience-specific messages |
| 7 | `response_evaluator` | Scores response quality /60 (QA gate) |

**Coded Tools** (`coded_tools/darc/`) — 4 Python tools registered in `darc.hocon`:

| Tool | API / deps | Purpose |
|------|------------|---------|
| `WeatherTool` | Open-Meteo (no key) | Live weather + short forecast trend |
| `GeocodingTool` | OpenStreetMap Nominatim (no key) | Coordinates, area type, location context |
| `SeverityCalculatorTool` | Pure Python | NDMA-style population + resource estimates |
| `ReportSaverTool` | Local filesystem | Saves `prompt.txt`, `report.txt`, `meta.json` under `run_archive/` |

---

## 🛠️ Customizing AI Agents

All agents are defined in `registries/darc.hocon` using Neuro-SAN's HOCON format.

### Changing the LLM model

`registries/darc.hocon` uses LangChain’s Mistral chat model (same shape as in-repo defaults). Adjust the `model` id to any Mistral API model you subscribe to:

```hocon
"llm_config": {
    "class": "langchain_mistralai.chat_models.ChatMistralAI",
    "model": "mistral-medium-latest",
    "temperature": 0
}
```

Set the **`MISTRAL_API_KEY`** environment variable (see `.env.example`). LangChain reads it automatically for `ChatMistralAI`.

### Changing agent instructions

Each agent has an `"instructions"` field — edit it to change behavior, tone, or output format. Example for the evaluator:

```hocon
"instructions": """
Score each dimension out of 10.
Be strict — only award 9-10 for exceptional responses.
"""
```

### Adding a new agent

Add a new entry to the `"tools"` array in `darc.hocon` and reference it from the coordinator's tool list.

---

## 🚀 Running

### Start the Neuro-SAN server (Terminal 1)

```powershell
.\start_server.bat
```

Or manually:
```powershell
$env:PYTHONPATH = (Get-Location).Path
$env:AGENT_MANIFEST_FILE = "registries/manifest.hocon"
$env:AGENT_TOOL_PATH = (Get-Location).Path
$env:MISTRAL_API_KEY = "your_key"
python -m neuro_san.service.main_loop.server_main_loop --http_port 30011
```

### Start the client (Terminal 2)

```powershell
$env:PYTHONPATH = (Get-Location).Path
$env:MISTRAL_API_KEY = "your_key"
python -m neuro_san.client.agent_cli --agent darc --http --host localhost --port 30011
```

### Example queries

```
Flood in Guwahati, Assam
Earthquake magnitude 6.5 in Manipur
Cyclone approaching Odisha coast
Landslide in Wayanad, Kerala
Drought emergency in Marathwada, Maharashtra
```

---

## 🔐 Environment Configuration

Copy `.env.example` to `.env` and configure:

```env
MISTRAL_API_KEY=your_mistral_api_key_here
AGENT_MANIFEST_FILE=registries/manifest.hocon
```

> In production, use proper environment variables instead of `.env` files.

---

## 🧰 Tech Stack

| Component | Technology | Cost |
|-----------|-----------|------|
| Agent framework | Neuro-SAN (Apache-2.0) | Free |
| LLM | Mistral (`mistral-medium-latest` via `ChatMistralAI` in `darc.hocon`; `MISTRAL_API_KEY`) | Per [Mistral pricing](https://mistral.ai/pricing) |
| Weather data | Open-Meteo API | Free (no key) |
| Geocoding | OpenStreetMap Nominatim | Free (no key) |
| Language | Python 3.11+ | Free |

---

## 📝 Notes

**Neuro-SAN Agents** — All orchestration logic lives in `registries/darc.hocon`. You can change agent behavior, LLM models, and instructions without touching Python code.

**Rate limits** — Mistral quotas depend on your plan and model. This network issues multiple LLM calls per run (seven agents); allow extra wall-clock time on constrained tiers.

**Live Data** — Weather and geocoding use real APIs with no key required. Every query returns actual current conditions for the location.

**NDMA Compliance** — Resource calculations are based on India's National Disaster Management Authority historical data. Estimates carry ±30% variance as noted in outputs.

---

## 🏆 Hackathon

**Theme:** Disaster Management Systems — AI for Social Good

**Event:** Neuro-SAN Agentic AI Hackathon — Cognizant AI Lab × IIIT Guwahati

**Team:** AA2 (IIIT Guwahati) — roster and roll numbers in [`summary/summary.md`](summary/summary.md).
