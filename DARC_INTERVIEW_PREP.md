# DARC — Interview Preparation Guide
## Disaster Autonomous Response Coordinator

---

# 1. WHAT IS THIS PROJECT?

**DARC** is a **7-agent AI system** that automates disaster response coordination in India.

- Input: a plain-text disaster description like `"Flood in Guwahati, Assam"`
- Output: a complete **Incident Management Report** in ~2 minutes including:
  - Severity classification + activation tier (DDMA / SDMA / NDMA)
  - Live weather + geographic risk profile
  - Affected population estimates + resource requirements
  - Time-phased NDMA-compliant action plan
  - 3 ready-to-send communications (Public / NGO / Government)
  - Quality score /60 with deployment recommendation

Built for the **Neuro-SAN Agentic AI Hackathon — Cognizant AI Lab × IIIT Guwahati**.

---

# 2. HIGH-LEVEL SYSTEM ARCHITECTURE

```
                    USER
                      │
          "Flood in Guwahati, Assam"
                      │
                      ▼
        ┌─────────────────────────────┐
        │   Neuro-SAN HTTP Server     │
        │   (port 30011)              │
        │                             │
        │   manifest.hocon            │
        │   └── darc.hocon            │
        │       └── 7 agents          │
        │           + 4 coded tools   │
        └─────────────────────────────┘
                      │
                      ▼
        ┌─────────────────────────────┐
        │   DARC COORDINATOR          │  ← Agent 1 (Front Man / Orchestrator)
        │   (darc_coordinator)        │
        └─────────────────────────────┘
                      │
        ┌─────────────┼──────────────────────────────────┐
        │             │             │          │          │
        ▼             ▼             ▼          ▼          ▼
  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌────────┐ ┌────────┐
  │ Alert    │ │Situation │ │ Impact   │ │Response│ │Comms   │
  │Validator │ │ Analyst  │ │Estimator │ │Planner │ │Officer │
  │(Agent 2) │ │(Agent 3) │ │(Agent 4) │ │(Agt 5) │ │(Agt 6) │
  └──────────┘ └──────────┘ └──────────┘ └────────┘ └────────┘
                    │              │
              ┌─────┴──────┐  ┌───┴──────────────┐
              │            │  │                  │
              ▼            ▼  ▼                  ▼
        ┌─────────┐  ┌─────────┐          ┌──────────┐
        │Weather  │  │Geocoding│          │Severity  │
        │  Tool   │  │  Tool   │          │Calculator│
        │(Open-   │  │  (OSM   │          │  Tool    │
        │ Meteo)  │  │Nominatim│          │ (Python) │
        └─────────┘  └─────────┘          └──────────┘
                      │
                      ▼
              ┌──────────────┐
              │ Response     │
              │ Evaluator    │  ← Agent 7 (QA Gate)
              │  (Agent 7)   │
              └──────────────┘
                      │
                      ▼
              ┌──────────────┐
              │ ReportSaver  │
              │    Tool      │
              │(saves to disk│
              │ run_archive/)│
              └──────────────┘
                      │
                      ▼
        ┌─────────────────────────────┐
        │  DARC INCIDENT MANAGEMENT   │
        │       REPORT (output)       │
        │  Sections 1-6 complete      │
        └─────────────────────────────┘
```

---

# 3. THE 7 AGENTS — ROLES & RESPONSIBILITIES

```
┌────┬──────────────────────────┬──────────────────────────────────────────────────┐
│ #  │ Agent Name               │ Job                                              │
├────┼──────────────────────────┼──────────────────────────────────────────────────┤
│ 1  │ darc_coordinator         │ ORCHESTRATOR — calls all 6 agents in order,      │
│    │                          │ compiles final report, calls ReportSaverTool     │
├────┼──────────────────────────┼──────────────────────────────────────────────────┤
│ 2  │ alert_validator          │ Classifies disaster type, severity level,        │
│    │                          │ activation tier (DDMA/SDMA/NDMA), alert priority │
├────┼──────────────────────────┼──────────────────────────────────────────────────┤
│ 3  │ situation_analyst        │ Calls WeatherTool + GeocodingTool, produces      │
│    │                          │ situational awareness: weather, area type,       │
│    │                          │ accessibility, secondary hazard risk             │
├────┼──────────────────────────┼──────────────────────────────────────────────────┤
│ 4  │ impact_estimator         │ Calls SeverityCalculatorTool, outputs affected   │
│    │                          │ population, casualty range, displaced persons,   │
│    │                          │ top 3 resources needed                           │
├────┼──────────────────────────┼──────────────────────────────────────────────────┤
│ 5  │ response_planner         │ Creates time-phased action plan:                 │
│    │                          │ 0-6h / 6-48h / 2-7 days, with agencies          │
├────┼──────────────────────────┼──────────────────────────────────────────────────┤
│ 6  │ communications_officer   │ Drafts 3 audience-specific messages:             │
│    │                          │ Public Advisory / NGO Notice / Govt Memo         │
├────┼──────────────────────────┼──────────────────────────────────────────────────┤
│ 7  │ response_evaluator       │ QA GATE — scores response /60 across 6           │
│    │                          │ dimensions, gives APPROVE / HOLD recommendation  │
└────┴──────────────────────────┴──────────────────────────────────────────────────┘
```

---

# 4. THE 4 CODED TOOLS — WHAT THEY DO

```
┌──────────────────────────┬──────────────────────────────────────────────────────┐
│ Tool                     │ What it does                                         │
├──────────────────────────┼──────────────────────────────────────────────────────┤
│ WeatherTool              │ Calls Open-Meteo API (free, no key)                  │
│                          │ Returns: temperature, rainfall mm/hr, wind speed,    │
│                          │ humidity, weather condition, 6-hour forecast trend   │
│                          │ Also assesses disaster relevance (CRITICAL/HIGH/etc) │
├──────────────────────────┼──────────────────────────────────────────────────────┤
│ GeocodingTool            │ Calls OpenStreetMap Nominatim (free, no key)         │
│                          │ Returns: lat/lon, area type (urban/rural/coastal),   │
│                          │ state, district, population estimate                 │
├──────────────────────────┼──────────────────────────────────────────────────────┤
│ SeverityCalculatorTool   │ Pure Python — NO external API                        │
│                          │ Uses NDMA India historical data + Census 2011        │
│                          │ Calculates: affected population, displaced persons,  │
│                          │ NDRF teams, relief camps, medical teams, food/water, │
│                          │ cost estimate in INR Crore                           │
├──────────────────────────┼──────────────────────────────────────────────────────┤
│ ReportSaverTool          │ Saves to run_archive/<timestamp>_<location>/         │
│                          │ Files: prompt.txt, report.txt, meta.json             │
│                          │ Called by coordinator after every run                │
└──────────────────────────┴──────────────────────────────────────────────────────┘
```

---

# 5. PIPELINE EXECUTION FLOW — STEP BY STEP

```
User: "Flood in Guwahati, Assam"
              │
              ▼
┌─────────────────────────────────────────────────────────────────────┐
│  STEP 1 — darc_coordinator receives input                           │
│  Calls agents in strict order (1 call each, no repeats)             │
└─────────────────────────────────────────────────────────────────────┘
              │
              ▼
┌─────────────────────────────────────────────────────────────────────┐
│  STEP 2 — alert_validator                                           │
│  Input:  "Flood in Guwahati, Assam"                                 │
│  Output: Disaster Type: FLOOD                                       │
│          Severity: STATE (major city + 2+ districts)                │
│          Alert: RED (immediate life threat)                         │
│          Activation Tier: Tier 2 — SDMA                             │
│          Priority: P1-CRITICAL                                      │
└─────────────────────────────────────────────────────────────────────┘
              │
              ▼
┌─────────────────────────────────────────────────────────────────────┐
│  STEP 3 — situation_analyst                                         │
│  Calls WeatherTool("Guwahati")                                      │
│    → temp: 25.2°C, rain: 0.1mm/hr, wind: 19.4 km/h, humidity: 79%  │
│    → 6h forecast: WORSENING — heavy rainfall expected               │
│  Calls GeocodingTool("Guwahati")                                    │
│    → lat: 26.13°N, lon: 91.86°E                                     │
│    → Area: Flood-prone plains (Brahmaputra basin)                   │
│  Output: Accessibility MODERATE, rescue window 24-36 hours          │
└─────────────────────────────────────────────────────────────────────┘
              │
              ▼
┌─────────────────────────────────────────────────────────────────────┐
│  STEP 4 — impact_estimator                                          │
│  Calls SeverityCalculatorTool(                                      │
│    disaster_type="flood",                                           │
│    severity_level="state",                                          │
│    area_type="flood-prone plains",                                  │
│    population_density="medium"                                      │
│  )                                                                  │
│  Math:                                                              │
│    base = 500,000 (state level)                                     │
│    × 2.5 (flood multiplier)                                         │
│    × 1.5 (medium density)                                           │
│    = 1,875,000 affected                                             │
│  Output: 3.75M at risk, 187-750 casualties, 1.25M displaced         │
└─────────────────────────────────────────────────────────────────────┘
              │
              ▼
┌─────────────────────────────────────────────────────────────────────┐
│  STEP 5 — response_planner                                          │
│  Output: Time-phased action plan                                    │
│  0-6h:   NDRF deploy 3 teams + 40 boats to Fancy Bazar — CRITICAL   │
│  6-48h:  SDRF airdrop food/water to 12 cut-off villages — CRITICAL  │
│  2-7d:   Medical units, embankment repair, power restoration        │
└─────────────────────────────────────────────────────────────────────┘
              │
              ▼
┌─────────────────────────────────────────────────────────────────────┐
│  STEP 6 — communications_officer                                    │
│  Output: 3 ready-to-send messages                                   │
│  Comm 1: Public Advisory (simple English + local language note)     │
│  Comm 2: NGO Coordination Notice (resource gaps, specific asks)     │
│  Comm 3: Government Inter-Agency Memo (formal, with resource table) │
└─────────────────────────────────────────────────────────────────────┘
              │
              ▼
┌─────────────────────────────────────────────────────────────────────┐
│  STEP 7 — response_evaluator (QA Gate)                              │
│  Scores 6 dimensions × 10 = /60                                     │
│  Completeness / Specificity / Time-sensitivity /                    │
│  Resource Accuracy / Communication Quality / NDMA Compliance        │
│  Output: TOTAL SCORE + APPROVE / HOLD recommendation                │
└─────────────────────────────────────────────────────────────────────┘
              │
              ▼
┌─────────────────────────────────────────────────────────────────────┐
│  STEP 8 — darc_coordinator compiles final report                    │
│  Sections 1-6 filled from all agent outputs                         │
│  Calls ReportSaverTool → saves to run_archive/                      │
└─────────────────────────────────────────────────────────────────────┘
              │
              ▼
        DARC INCIDENT MANAGEMENT REPORT (complete)
```

---

# 6. SEVERITY CALCULATOR MATH — HOW IT WORKS

```
INPUTS:
  disaster_type = "flood"
  severity_level = "state"
  area_type = "coastal"
  population_density = "high"

STEP 1: Base affected population by severity
  district  →    50,000
  state     →   500,000   ← used here
  national  → 2,000,000

STEP 2: Disaster type multiplier (spread factor)
  flood     → 2.5
  earthquake→ 1.8
  cyclone   → 3.0
  landslide → 0.4
  drought   → 5.0

STEP 3: Population density multiplier
  high   → 3.0
  medium → 1.5
  low    → 0.7

STEP 4: Area type modifier
  coastal    → 1.3
  urban      → 1.8
  mountain   → 0.6
  other      → 1.0

STEP 5: Affected population
  = 500,000 × 2.5 × 3.0 × 1.3 = 4,875,000

STEP 6: Displaced persons
  flood displacement rate = 35%
  = 4,875,000 × 0.35 = 1,706,250

STEP 7: Resources
  NDRF teams    = ceil(4,875,000 × 0.5 / 100,000) = 25 teams
  Relief camps  = ceil(1,706,250 / 5,000)          = 342 camps
  Medical teams = ceil(4,875,000 × 2.0 / 50,000)  = 195 teams
  Food packets  = 1,706,250 × 3 × 7 days           = 35,831,250
  Water (L)     = 1,706,250 × 15 × 7 days          = 179,156,250

STEP 8: Cost estimate
  flood cost per displaced = ₹5,000
  = 1,706,250 × 5,000 = ₹853.1 Crore

NOTE: All estimates carry ±30% variance (NDMA standard)
```

---

# 7. WHAT IS NEURO-SAN? (Explain Simply)

```
Neuro-SAN = Cognizant AI Lab's open-source multi-agent framework

Traditional LLM call:
  User → LLM → Answer
  Problem: One model does everything. No specialization.

Neuro-SAN multi-agent:
  User → Coordinator Agent
           ├── Agent A (specialist)
           ├── Agent B (specialist)
           └── Agent C (specialist)
  Each agent has its own instructions, tools, and LLM call.
  Coordinator assembles the final output.

KEY CONCEPTS:
  Front Man    = The entry-point agent (darc_coordinator)
                 It's the only agent the user talks to directly.
  Sub-agents   = Specialist agents called by the coordinator
  CodedTools   = Python classes that extend CodedTool interface
                 They do real work: API calls, math, file I/O
  HOCON config = All agent definitions live in darc.hocon
                 Change behavior WITHOUT touching Python code

WHY NEURO-SAN OVER PLAIN LANGCHAIN?
  ✓ Built-in agent orchestration (no manual chaining)
  ✓ HOCON config = non-engineers can modify agent behavior
  ✓ Server/client architecture (agents run as a service)
  ✓ Front-man pattern enforces single entry point
```

---

# 8. HOCON CONFIGURATION — HOW AGENTS ARE DEFINED

```hocon
// registries/darc.hocon (simplified)

{
  "llm_config": {
    "class": "langchain_mistralai.chat_models.ChatMistralAI",
    "model": "mistral-medium-latest",
    "temperature": 0          // deterministic outputs
  },

  "tools": [
    {
      "name": "darc_coordinator",    // Agent 1 — Front Man
      "function": {
        "description": "...",
        "parameters": { ... }
      },
      "instructions": "...",         // LLM system prompt
      "tools": [                     // Which agents/tools it can call
        "alert_validator",
        "situation_analyst",
        "impact_estimator",
        "response_planner",
        "communications_officer",
        "response_evaluator",
        "ReportSaverTool"
      ]
    },

    {
      "name": "WeatherTool",         // CodedTool (Python class)
      "class": "coded_tools.darc.weather_tool.WeatherTool",
      "function": { ... }
    }
  ]
}
```

---

# 9. TECH STACK TABLE

```
┌──────────────────────┬──────────────────────────────┬──────────────────────┐
│ Component            │ Technology                   │ Cost                 │
├──────────────────────┼──────────────────────────────┼──────────────────────┤
│ Agent Framework      │ Neuro-SAN (Apache-2.0)       │ Free                 │
│ LLM                  │ Mistral (mistral-medium-      │ Paid (per token)     │
│                      │ latest via ChatMistralAI)    │                      │
│ Weather Data         │ Open-Meteo API               │ Free (no key)        │
│ Geocoding            │ OpenStreetMap Nominatim      │ Free (no key)        │
│ Impact Math          │ Pure Python (NDMA data)      │ Free                 │
│ Report Storage       │ Local filesystem             │ Free                 │
│ Language             │ Python 3.11+                 │ Free                 │
│ Config Format        │ HOCON                        │ Free                 │
└──────────────────────┴──────────────────────────────┴──────────────────────┘
```

---

# 10. PROJECT FILE STRUCTURE — EXPLAINED

```
DARC-Project/
│
├── registries/
│   ├── manifest.hocon     ← Tells Neuro-SAN which agent networks exist
│   └── darc.hocon         ← THE BRAIN: all 7 agents + 4 tools defined here
│
├── coded_tools/
│   └── darc/
│       ├── weather_tool.py              ← Open-Meteo API calls
│       ├── geocoding_tool.py            ← OpenStreetMap Nominatim calls
│       ├── severity_calculator_tool.py  ← Pure Python NDMA math
│       └── report_saver_tool.py         ← Saves run_archive/ files
│
├── docs/
│   ├── sample_outputs/    ← Example reports (Assam flood, Manipur quake, etc.)
│   └── test_queries/      ← Example input prompts
│
├── summary/
│   ├── architecture.md    ← System design doc
│   └── summary.md         ← Project summary + team info
│
├── logs/                  ← Runtime logs (gitignored)
├── start_server.bat       ← One-click Windows server start
├── requirements.txt
└── .env.example           ← MISTRAL_API_KEY + AGENT_MANIFEST_FILE
```

---

# 11. HOW TO RUN IT (2 Terminals)

```
TERMINAL 1 — Start the Neuro-SAN server:
  .\start_server.bat
  Server listens on: http://localhost:30011

TERMINAL 2 — Start the client:
  python -m neuro_san.client.agent_cli \
    --agent darc --http --host localhost --port 30011

  Then type your query:
  > Flood in Guwahati, Assam
  > Earthquake magnitude 6.5 in Manipur
  > Cyclone approaching Odisha coast

OUTPUT:
  - Printed to terminal (full 6-section report)
  - Saved to run_archive/<timestamp>_<location>/
    ├── prompt.txt   (original query)
    ├── report.txt   (full report)
    └── meta.json    (metadata: timestamp, location, paths)
```

---

# 12. INDIA DISASTER MANAGEMENT TIERS — NDMA FRAMEWORK

```
TIER 3: NATIONAL (NDMA)
  National Disaster Management Authority
  Activated when: multiple states affected, 500+ deaths,
                  or state capacity overwhelmed
  Resources: NDRF (National Disaster Response Force)
             Central funds, Army, Air Force

TIER 2: STATE (SDMA)
  State Disaster Management Authority
  Activated when: 3+ districts affected, major city impacted
  Resources: SDRF (State Disaster Response Force)
             State police, PWD, Health Dept

TIER 1: DISTRICT (DDMA)
  District Disaster Management Authority
  Activated when: 1-2 districts affected
  Resources: Local police, fire brigade, district admin

DARC automatically determines which tier to activate
based on disaster type, severity, and geographic spread.
```

---

# 13. EVALUATION LOOP — WHY AGENT 7 MATTERS

```
Most AI systems:
  Input → Process → Output
  No quality check before delivery.

DARC's evaluation loop:
  Input → 6 agents process → Agent 7 scores → Output

Agent 7 (response_evaluator) scores 6 dimensions:
  1. Completeness      /10  (all sections present?)
  2. Specificity       /10  (quantities, timelines, agencies?)
  3. Time-sensitivity  /10  (0-2 hour actions appropriate?)
  4. Resource Accuracy /10  (estimates match disaster scale?)
  5. Communication     /10  (3 messages audience-appropriate?)
  6. NDMA Compliance   /10  (follows Indian frameworks?)

  TOTAL: X / 60

  54-60 → APPROVE (deploy immediately)
  42-53 → APPROVE WITH NOTES (minor revisions)
  30-41 → ADEQUATE (review before sending)
  <30   → HOLD FOR REVISION

WHY THIS MATTERS:
  In disaster response, a bad plan is worse than no plan.
  The QA gate ensures the output meets minimum standards
  before it reaches real coordinators.
```

---

# 14. WHAT MAKES DARC DIFFERENT (Interview Talking Points)

```
1. SPECIALIZATION
   7 agents each do ONE thing well.
   vs. a single LLM trying to do everything at once.
   Result: each section of the report is expert-quality.

2. LIVE DATA (not simulated)
   WeatherTool calls Open-Meteo in real-time.
   GeocodingTool calls OpenStreetMap in real-time.
   Every run reflects actual current conditions.

3. DETERMINISTIC MATH
   SeverityCalculatorTool uses pure Python + NDMA data.
   Population estimates are reproducible and explainable.
   Not "hallucinated" by the LLM.

4. EVALUATION LOOP
   Agent 7 is a QA gate — nothing ships without a score.
   This is a safety-critical domain; quality matters.

5. 3 COMMUNICATION AUDIENCES
   Public (simple, actionable, local language note)
   NGO (operational, resource gaps, coordination)
   Government (formal, bureaucratic, escalation chain)
   All 3 in one automated run.

6. ZERO-KEY EXTERNAL APIS
   Weather + geocoding require no API keys.
   Only Mistral requires a key.
   Low barrier to run.

7. CONFIG-DRIVEN
   All agent behavior lives in darc.hocon.
   Change instructions, model, or tools without Python.
   Non-engineers can tune agent behavior.
```

---

# 15. SAMPLE OUTPUT STRUCTURE

```
# DARC INCIDENT MANAGEMENT REPORT

## SECTION 1 — INCIDENT CLASSIFICATION
  Disaster Type, Severity, Alert Level, Coordinates,
  Immediate Life Risk

## SECTION 2 — SITUATION ASSESSMENT
  Live weather numbers, area type, rescue feasibility,
  recommended response window

## SECTION 3 — IMPACT ESTIMATION
  Population at risk, casualty range, displaced persons,
  top 3 resources needed

## SECTION 4 — RESPONSE PLAN SUMMARY
  Top 5 critical actions with agency + priority
  (NDRF / SDRF / Police / Health Dept / Army)

## SECTION 5 — COMMUNICATIONS PACKAGE
  COMM 1: Public Advisory (safety instructions, helplines)
  COMM 2: NGO Coordination Notice (resource gaps, asks)
  COMM 3: Government Inter-Agency Memo (formal, with table)

## SECTION 6 — QUALITY EVALUATION
  Score /60 across 6 dimensions
  Mandatory checklist (NDRF, EOC, helplines, escalation...)
  DEPLOYMENT RECOMMENDATION: APPROVE / HOLD
```

---

# 16. QUICK 60-SECOND SUMMARY FOR INTERVIEW

```
"DARC is a 7-agent AI system I built for a hackathon
at IIIT Guwahati, using Cognizant AI Lab's Neuro-SAN
multi-agent framework.

The problem: when a disaster hits in India, coordinators
spend hours manually classifying severity, gathering data,
estimating impact, drafting plans, and writing communications.

DARC automates all of that in ~2 minutes.

You type 'Flood in Guwahati, Assam'. The coordinator agent
calls 6 specialist agents in sequence: one classifies the
alert, one fetches live weather and geocoding data, one runs
NDMA-based population math in pure Python, one writes the
action plan, one drafts 3 audience-specific communications,
and the last one scores the entire response out of 60 as a
QA gate.

The output is a complete Incident Management Report saved
to disk — ready for real coordinators to act on.

The whole system is configured in a HOCON file — no Python
changes needed to modify agent behavior or swap the LLM."
```

---

*Good luck with your interview!*
