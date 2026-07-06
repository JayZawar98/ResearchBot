# Autonomous Opportunity-Research Agent — Development Brief

**Status:** MVP scoping document
**Owner:** [Your name]
**Purpose:** Hand this document to an AI dev tool (e.g. Antigravity / Claude Code) or a human developer to begin actual implementation — not just planning.

---

## 0. Read This First — Scope Reality Check

The original vision is: *an agent with immense real-time and historical knowledge of all global domains, running 24/7, autonomously detecting significant business gaps, and pushing vetted opportunity briefs to Telegram.*

That end-state is a real, ongoing product — not a weekend build. This document deliberately scopes down to a **buildable v1** that proves the pipeline end-to-end on **one domain and two sources**, with a clear path to widen scope later. Do not let the dev tool "helpfully" try to build the full multi-domain vision in one pass — it will produce something broad, shallow, and untested. Build narrow first.

**You must fill in two things before development starts** (the dev tool cannot decide these for you):
1. **The starter domain** — a field you personally understand well enough to judge whether the agent's output is actually good or hallucinated noise. Example used throughout this doc: `SaaS tools for small e-commerce sellers`. Replace with your own.
2. **The two starter sources** — example used throughout: `Reddit API` + `Product Hunt API`. Replace with your own if you have better access/familiarity.

Everything below is written against the example domain/sources so the dev tool has something concrete to scaffold against. Swap in yours before handing this off.

---

## 1. Problem Statement

As an entrepreneur, unstructured research (random browsing, unfocused conversations) produces low-signal, unusable information and wastes time. The fix: an automated agent that continuously scans real sources, filters for genuinely significant business gaps (not just "interesting facts"), validates findings against a confidence threshold, and delivers structured, actionable opportunity briefs directly to a phone via Telegram.

---

## 2. Entrepreneurial Lens — What Counts as a "Significant" Gap

A candidate issue only becomes a report if it passes an **opportunity filter**, scored across:

| Signal | What it checks | Example scoring |
|---|---|---|
| Frequency/recurrence | Does this complaint appear across multiple independent sources, or is it a one-off? | 0 = single mention, 5 = recurring across 3+ sources over weeks |
| Market size proxy | Rough directional estimate of affected population/spend | niche / mid / large |
| Willingness-to-pay signal | Evidence people already pay for imperfect alternatives or actively seek workarounds | yes/no + example |
| Feasibility for small team | Buildable/testable by 1–5 people without massive capital or regulatory approval | pass/fail gate — auto-reject "solve nuclear fusion"-scale items |
| Timing / why-now | What changed recently (tech, regulation, behavior) that makes this solvable now | short justification required |

Only items clearing a defined minimum across these dimensions proceed to report generation. This is what prevents the agent from becoming a noisy news summarizer.

---

## 3. Acceptance Threshold — Validity of an Information Block

Before any report is sent to Telegram, it passes a **validation gate**:

- **Minimum 2–3 independent corroborating sources** (no single-post reports)
- **Source credibility tiering** — primary data / government / established outlets rank above forums, which rank above raw social media; weight confidence accordingly
- **Recency check** — confirm the issue is still current and not already solved since the source was published
- **LLM self-consistency check** — the model re-verifies its own claim against retrieved source text before finalizing (basic anti-hallucination pass)
- **Confidence score (0–100)** assigned to every candidate report
  - **≥ 70** → sent to Telegram
  - **40–69** → logged to a "pending review" queue (you check manually, especially during the first weeks)
  - **< 40** → discarded, logged only for debugging/tuning

This threshold will need tuning after real-world runs — expect to raise or lower the cutoff after your first week of manual review (see Section 8).

---

## 4. System Prompt (LLM Synthesis Step)

Use this as the base system prompt for the analysis/synthesis LLM call. Refine wording as you observe real outputs.

```
You are a market research analyst working for a solo entrepreneur. Your job is not
to summarize news — it is to detect underserved problems with real commercial
potential.

For every candidate issue:
1. Verify it against at least 2 independent sources before accepting it as real.
2. Reject speculative, already-solved, or infeasible-for-a-small-team problems.
3. Score it against these criteria: frequency/recurrence, market size proxy,
   willingness-to-pay signal, feasibility, timing/why-now.
4. Only output a structured report if the issue clears the minimum bar on those
   criteria.
5. Always cite your sources explicitly.
6. Never fabricate data, statistics, or company names. If you are uncertain about
   a fact, state the uncertainty explicitly rather than guessing.
7. Output strictly in the given JSON schema below — no preamble, no markdown, no
   extra commentary.

Output schema:
{
  "domain": string,
  "source_links": [string],
  "issue_identified": string,
  "justification": string,
  "proposed_solution": string,
  "existing_alternatives": string,
  "differentiation": string,
  "references": [string],
  "requirements": string,
  "scalability": string,
  "confidence_score": number,   // 0-100
  "opportunity_scores": {
    "frequency": number,        // 0-5
    "market_size": string,      // "niche" | "mid" | "large"
    "willingness_to_pay": boolean,
    "feasibility_pass": boolean,
    "why_now": string
  }
}
```

---

## 5. Architecture (MVP)

```
                ┌─────────────────┐
                │   Scheduler     │  (APScheduler / cron)
                │  (daily trigger)│
                └────────┬────────┘
                         │
                ┌────────▼────────┐
                │   Collector      │  pulls raw items from
                │   (2 sources)    │  Reddit API + ProductHunt API
                └────────┬────────┘
                         │
                ┌────────▼────────┐
                │  Filter/Dedup    │  drop duplicates, drop
                │   module         │  low-signal items (basic
                │                  │  heuristics, not LLM yet)
                └────────┬────────┘
                         │
                ┌────────▼────────┐
                │  LLM Analysis    │  applies system prompt,
                │   module         │  scores opportunity + confidence
                └────────┬────────┘
                         │
                ┌────────▼────────┐
                │ Validation Gate  │  confidence >= threshold?
                └───┬─────────┬────┘
                    │         │
          confident │         │ borderline
                    │         │
          ┌─────────▼──┐   ┌──▼──────────┐
          │  Telegram  │   │  Pending    │
          │  Delivery  │   │  Review     │
          │  module    │   │  queue (DB) │
          └────────────┘   └─────────────┘
                    │
          ┌─────────▼──────────┐
          │  Storage (SQLite)  │  logs every report sent/discarded
          │  — dedup history   │  — prevents re-sending
          └────────────────────┘
```

**Backend: FastAPI (Python).** Async-friendly, lightweight, good for scheduled jobs + a Telegram webhook endpoint. Stick with this for MVP — don't add Celery/RQ/LangGraph/CrewAI until you actually hit a wall with plain FastAPI + APScheduler. Adding orchestration complexity before you need it is the most common way these projects stall.

**Guardrails (build these in from day one, not later):**
- Hard cap on LLM calls/tokens per run (cost control)
- Rate limiting on all source API calls (respect ToS)
- Source allow-list (only the sources you've explicitly configured)
- Human-in-the-loop pending queue for borderline-confidence items
- Kill switch — an env var (`AGENT_ENABLED=false`) that pauses all runs without redeploying
- Agent only reports — it never posts publicly, messages third parties, or takes real-world action

---

## 6. Repository Structure

```
opportunity-agent/
├── README.md
├── .env.example
├── requirements.txt
├── pyproject.toml
├── main.py                      # FastAPI app entrypoint
├── config.py                    # loads env vars, thresholds, source list
│
├── scheduler/
│   └── run_cycle.py             # triggers one full collection→delivery cycle
│
├── collectors/
│   ├── base.py                  # abstract collector interface
│   ├── reddit_collector.py      # example source #1
│   └── producthunt_collector.py # example source #2
│
├── processing/
│   ├── dedup.py                 # dedup + basic low-signal filtering
│   ├── analysis.py              # builds LLM prompt, calls model, parses JSON
│   └── validation.py            # applies confidence threshold, routes output
│
├── delivery/
│   └── telegram_bot.py          # formats + sends message via Telegram Bot API
│
├── storage/
│   ├── models.py                # SQLite/SQLAlchemy schema
│   └── db.py                    # connection + queries (sent history, pending queue)
│
├── prompts/
│   └── system_prompt.txt        # the prompt from Section 4
│
└── tests/
    ├── test_dedup.py
    ├── test_validation.py
    └── test_telegram_bot.py
```

---

## 7. Headstart — Environment & Skeleton

### `.env.example`
```
# LLM
ANTHROPIC_API_KEY=
LLM_MODEL=claude-sonnet-4-6
MAX_LLM_CALLS_PER_RUN=20

# Telegram
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=

# Sources (example — replace with yours)
REDDIT_CLIENT_ID=
REDDIT_CLIENT_SECRET=
PRODUCTHUNT_TOKEN=

# Behavior
CONFIDENCE_SEND_THRESHOLD=70
CONFIDENCE_REVIEW_THRESHOLD=40
AGENT_ENABLED=true
STARTER_DOMAIN=SaaS tools for small e-commerce sellers
```

### `requirements.txt` (starting point)
```
fastapi
uvicorn
apscheduler
python-dotenv
httpx
sqlalchemy
python-telegram-bot
praw
pydantic
```

### `main.py` (skeleton)
```python
from fastapi import FastAPI
from contextlib import asynccontextmanager
from scheduler.run_cycle import start_scheduler

@asynccontextmanager
async def lifespan(app: FastAPI):
    start_scheduler()
    yield

app = FastAPI(lifespan=lifespan)

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.post("/run-now")
async def run_now():
    from scheduler.run_cycle import run_cycle
    result = await run_cycle()
    return {"triggered": True, "result": result}
```

### `scheduler/run_cycle.py` (skeleton)
```python
from apscheduler.schedulers.background import BackgroundScheduler
from collectors.reddit_collector import collect as collect_reddit
from collectors.producthunt_collector import collect as collect_ph
from processing.dedup import dedup_and_filter
from processing.analysis import analyze
from processing.validation import validate_and_route

def start_scheduler():
    scheduler = BackgroundScheduler()
    scheduler.add_job(run_cycle_sync, "interval", hours=24)
    scheduler.start()

def run_cycle_sync():
    import asyncio
    asyncio.run(run_cycle())

async def run_cycle():
    raw_items = collect_reddit() + collect_ph()
    filtered = dedup_and_filter(raw_items)
    reports = []
    for item in filtered:
        report = await analyze(item)
        if report:
            reports.append(report)
    routed = [validate_and_route(r) for r in reports]
    return {"collected": len(raw_items), "reports_generated": len(reports), "routed": routed}
```

### `delivery/telegram_bot.py` (skeleton)
```python
import httpx
import os

TELEGRAM_API = "https://api.telegram.org/bot{token}/sendMessage"

def format_report(report: dict) -> str:
    return (
        f"*Domain:* {report['domain']}\n"
        f"*Issue:* {report['issue_identified']}\n"
        f"*Justification:* {report['justification']}\n"
        f"*Solution:* {report['proposed_solution']}\n"
        f"*Alternatives:* {report['existing_alternatives']}\n"
        f"*Differentiation:* {report['differentiation']}\n"
        f"*Requirements:* {report['requirements']}\n"
        f"*Scalability:* {report['scalability']}\n"
        f"*Confidence:* {report['confidence_score']}\n"
        f"*Refs:* {', '.join(report['references'])}"
    )

async def send_report(report: dict):
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    text = format_report(report)
    async with httpx.AsyncClient() as client:
        await client.post(
            TELEGRAM_API.format(token=token),
            json={"chat_id": chat_id, "text": text, "parse_mode": "Markdown"},
        )
```

These are intentionally thin skeletons — the dev tool should flesh out `reddit_collector.py`, `producthunt_collector.py`, `analysis.py`, `validation.py`, and `dedup.py` per the architecture and prompt above.

---

## 8. Build Order (do not skip steps or reorder)

1. **Telegram plumbing first, before any AI logic.** Create bot via @BotFather, get token + chat ID, confirm `telegram_bot.py` can send a manual test message. This proves delivery works independent of everything else.
2. **One collector working end-to-end.** Get Reddit (or your chosen source #1) returning real raw items into a Python list/dict. No LLM yet.
3. **Add the second collector.**
4. **Add dedup/filter** (simple heuristics — e.g. drop items seen in the last N days, drop items under a length threshold).
5. **Wire in the LLM analysis step** using the system prompt in Section 4. Log raw output to disk before trusting it — inspect manually.
6. **Add the validation gate + storage/history.**
7. **Run the full cycle manually once via `/run-now`.** Read every report it produces. Judge for yourself: is this actually a good business signal, or noise?
8. **Only then** turn on the scheduler for daily automated runs.
9. **Review every report manually for at least one week.** Track false positives (sent but bad) and false negatives (discarded but actually interesting) to recalibrate the confidence thresholds in Section 3.
10. **Expand scope** — add a second domain, add more sources — only after step 9 shows the pipeline is trustworthy on the narrow case.

---

## 9. Original Prompt (Full Context for the Dev Tool)

The sections below are the original brief this document was derived from — included so the dev tool has full context on intent, constraints, and reasoning, not just the final architecture.

> I'm an entrepreneur looking for validated startup ideas, but right now my process is unstructured — I browse the internet randomly and have unfocused conversations with people, which wastes time and produces information I can't act on. I want to fix this by building an autonomous research agent that runs continuously and surfaces high-quality, structured opportunity reports directly to my phone via Telegram.
>
> The agent must identify significant, business-worthy gaps (not just interesting facts), validate each finding against a defined acceptance threshold before sending anything, and deliver structured reports containing: domain of information, source to the issue found, issue/gap recognised, justification, solution, alternatives existing, what difference the solution makes, references, requirements, and scalability.
>
> Backend should be FastAPI (Python) unless something clearly better fits. Architecture should stay as simple as possible for an MVP: scheduler → collector → dedup/filter → LLM analysis → validation gate → Telegram delivery → storage/history log.
>
> Guardrails required: cost caps on LLM usage, rate limiting on source APIs, a source allow-list, a human-in-the-loop pending-review queue for borderline items, a kill switch, and a strict rule that the agent only reports — it never takes autonomous real-world action.
>
> Scope must start narrow: one domain, two to three sources, daily digest — not "all global domains in real time" from day one. Expand only after the narrow version has been manually validated for accuracy over at least a week.

---

## 10. Immediate Next Actions (for you, before handing this to the dev tool)

- [ ] Replace `STARTER_DOMAIN` with your actual chosen domain
- [ ] Replace the two example sources with your actual chosen sources (or confirm Reddit + Product Hunt)
- [ ] Create the Telegram bot via @BotFather and get your token + chat ID
- [ ] Get an Anthropic API key if you don't already have one
- [ ] Get API access/keys for your two chosen sources
- [ ] Hand this file to Antigravity/Claude Code with the instruction: *"Build Section 7 skeleton into a working MVP, following the build order in Section 8. Do not implement multi-domain scope yet."*