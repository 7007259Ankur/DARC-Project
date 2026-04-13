# DARC Architecture

## System Overview

DARC (Disaster Autonomous Response Coordinator) is a 7-agent AI system built on
the [Neuro-SAN](https://github.com/cognizant-ai-lab/neuro-san) multi-agent orchestration framework. It automates disaster response
coordination, turning a multi-hour manual coordination workflow into an automated pipeline (target: roughly two minutes end-to-end under normal API conditions).

## Agent Network Diagram

```
User Input: "Flood in Guwahati, Assam"
         │
         ▼
┌─────────────────────┐
│  DARC COORDINATOR   │  ← Front Man (Agent 1)
│  (Orchestrator)     │    Routes to all sub-agents
└─────────────────────┘
         │
    ┌────┴────┬──────────┬──────────┬──────────┬──────────┐
    ▼         ▼          ▼          ▼          ▼          ▼
┌───────┐ ┌───────┐  ┌───────┐  ┌───────┐  ┌───────┐  ┌───────┐
│ Alert │ │ Sit.  │  │Impact │  │Resp.  │  │Comms  │  │Eval.  │
│Valida-│ │Analyst│  │Estima-│  │Planner│  │Officer│  │(QA)   │
│  tor  │ │       │  │  tor  │  │       │  │       │  │       │
└───────┘ └───┬───┘  └───┬───┘  └───────┘  └───────┘  └───────┘
  (Agent 2)   │ (Agent3) │ (Agent 4)  (Agent 5)  (Agent 6) (Agent7)
              │          │
         ┌────┴────┐  ┌──┴───────────┐
         │ Weather │  │  Severity    │
         │  Tool   │  │  Calculator  │
         │(Open-   │  │  Tool        │
         │Meteo)   │  │  (Python)    │
         └─────────┘  └──────────────┘
         ┌─────────┐
         │Geocoding│
         │  Tool   │
         │ (OSM)   │
         └─────────┘
```

## Agent Responsibilities

| Agent | Role | Key Output |
|-------|------|------------|
| DARC Coordinator | Orchestration | Final compiled report |
| Alert Validator | Classification | Severity level, activation tier |
| Situation Analyst | Situational awareness | Live weather + geographic context |
| Impact Estimator | Quantification | Affected population, resource needs |
| Response Planner | Action planning | Time-phased action plan |
| Communications Officer | Communication drafting | 3 audience-specific messages |
| Response Evaluator | Quality assurance | Score /60 + deployment recommendation |

## Key Technical Features

- **Neuro-SAN orchestration**: Front-man coordinator (`darc_coordinator`) delegates to six specialist agents in a fixed pipeline (see `registries/darc.hocon`).
- **Evaluation loop**: `response_evaluator` (Agent 7) scores the package before the coordinator finalizes the report.
- **Live API integration**: Weather via Open-Meteo; geocoding via OpenStreetMap Nominatim (no keys required for those APIs).
- **CodedTools**: Four Python tools — `WeatherTool`, `GeocodingTool`, `SeverityCalculatorTool` (deterministic NDMA-style estimates), and `ReportSaverTool` (writes `run_archive/<timestamp>_<location>/` with prompt, report, and metadata).
- **HOCON configuration**: Agent definitions, tools, and global `llm_config` live in `registries/darc.hocon` (served via `registries/manifest.hocon`).
