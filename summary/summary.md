# DARC — Project Summary

## Team — AA2

| Role | Name | Roll no. | Institution |
|------|------|----------|-------------|
| Team lead | Abhishek Kumar | 2201007 | IIIT Guwahati |
| Member | Ankur Gupta | 2201028 | IIIT Guwahati |

## Problem Statement

When a disaster strikes in India, the first hours are critical. During this window,
disaster management officials must simultaneously classify severity, gather
situational data, estimate impact, draft a response plan, and prepare communications
for multiple audiences — often under time pressure and with fragmented tooling.

Floods and other hazards still drive significant human and economic loss; shortening
the time to a **structured first-pass** briefing and comms package can help teams act sooner.

## Solution

DARC automates the initial response pipeline using seven specialized AI agents orchestrated in Neuro-SAN. Under normal API latency, a full run is on the order of minutes (not a single chat turn). The system **acts**: it calls live weather and geocoding APIs, runs deterministic severity math in Python, and produces structured outputs including audience-specific communications.

## What Makes DARC Different

1. **7-agent specialization**: Each agent has a single, specific job
2. **Evaluation loop**: Agent 7 scores the response before delivery (QA gate)
3. **Live APIs**: Real weather and geocoding data — not simulated
4. **3 communication audiences**: Public / NGO / Government drafts in one run
5. **Neuro-SAN features**: Front-man coordinator, sub-agents, four CodedTools, evaluator agent, and external HTTP APIs where applicable

## Technology Stack

| Component | Technology | Cost |
|-----------|-----------|------|
| Agent framework | Neuro-SAN | Free (Apache-2.0) |
| LLM | Mistral — `ChatMistralAI` with `mistral-medium-latest` in `registries/darc.hocon` | API key: `MISTRAL_API_KEY` ([Mistral console](https://console.mistral.ai/)); pricing per Mistral plan |
| Weather data | Open-Meteo API | Free (no key) |
| Geocoding | OpenStreetMap Nominatim | Free (no key) |
| Language | Python 3.11+ | Free |

## Impact

By compressing classification, situational pulls, impact estimates, planning, comms drafts, and QA into one automated pipeline, DARC is intended to shorten the wall-clock time coordinators spend on **initial** documentation and messaging — supporting faster activation of NDRF, relief camps, and inter-agency coordination in the critical early window. (Timings depend on model latency, rate limits, and network conditions.)
