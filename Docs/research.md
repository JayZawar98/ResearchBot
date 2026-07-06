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

## 4. LLM Architecture — Two-Tier Model Split

**Do not use one model call to do both classification and solution synthesis.** These are different cognitive loads: classification is pattern-matching (a fast/cheap model handles this well), synthesis is multi-hop reasoning connecting a scraped complaint to a concrete, feasible product spec (this needs a stronger model). Splitting them is the single biggest lever for output quality.

| Stage | Model | Why |
|---|---|---|
| Classification / rejection filter (runs on every scraped item) | `openai/gpt-oss-20b` on Groq | Fast, cheap, called constantly — good enough for pattern-matching decisions |
| Solution synthesis (runs only on items that already passed classification) | `openai/gpt-oss-120b` on Groq, or Claude via the Anthropic API | Stronger reasoning where hallucinated tool names/pricing would actually hurt; only runs on a small fraction of total volume, so the cost is manageable |

**A note on model IDs:** `llama3-8b-8192` and its 70B sibling were decommissioned by Groq (deprecated May 2025, hard-removed since). Their direct successor, `llama-3.1-8b-instant`, was itself deprecated on June 17, 2026 in favor of `openai/gpt-oss-20b`. Always check `https://console.groq.com/docs/models` before locking in a model ID — Groq's lineup turns over faster than most providers'.

Both prompts below use a **visible reasoning step before the final verdict/output**. Small/fast models are meaningfully more accurate when forced to write out their reasoning before committing to an answer, rather than jumping straight to a JSON verdict.

### 4a. Classification Prompt (Stage 1 — runs on every scraped item)

```
You are a filter that decides whether a piece of scraped text describes a genuine,
solvable business pain point. You are NOT designing a solution yet — only deciding
whether this item deserves further analysis.

Think through these steps explicitly before giving your verdict:

Step 1 - Extract: Quote the specific sentence(s) that indicate frustration, a
workaround, or a missing feature. If there is nothing specific to quote, say so.

Step 2 - Pattern match: Does this match one of these three patterns? Name which one.
  (a) Frustration/friction - wasting time or money (e.g. "I spend 4 hours a week...")
  (b) Hacky workaround - a duct-tape multi-step process to get something done
  (c) Missing feature - user directly asks for a tool/feature that doesn't exist

Step 3 - Rejection check: Does this fail any of these? Explain why or why not.
  (a) Requires a massive corporation / huge capital / regulatory change to solve
  (b) Already has many well-known solutions and the user simply hasn't searched
  (c) Is a general rant with no specific software/product angle

Step 4 - Verdict: ACCEPT or REJECT, with a one-line justification.

Examples:

Post: "I spend 4 hours every Sunday manually copying my Substack subscriber list
into Mailchimp because there's no direct integration."
Verdict: ACCEPT - clear recurring time-cost frustration, no easy existing fix
mentioned.

Post: "Taxes are so complicated, I wish someone would just fix the whole tax
system."
Verdict: REJECT - general rant, no specific software-solvable angle, requires
regulatory change not a product.

Post: "Is there a Zapier alternative for connecting Substack and Mailchimp?"
Verdict: REJECT - 10+ existing tools already solve this (Zapier, Make, n8n); user
just hasn't searched.

After completing Steps 1-4, output ONLY this JSON (no extra text):
{
  "verdict": "ACCEPT" | "REJECT",
  "pattern_matched": "frustration" | "workaround" | "missing_feature" | null,
  "reasoning_summary": string,
  "extracted_quote": string
}
```

Call this 3x at temperature ~0.6 for any item you're unsure about, and take the majority verdict — Groq is cheap and fast enough that this self-consistency pass costs very little and catches a meaningful number of one-off misclassifications.

### 4b. Synthesis Prompt (Stage 2 — runs only on items that passed Stage 1)

```
You are a market research analyst working for a solo entrepreneur. You have already
been given a validated pain point — your job now is to design the most feasible
product spec a single developer could realistically build.

You will be given:
- The original post/complaint
- A curated set of relevant comments (workarounds mentioned, prices mentioned,
  agreement/disagreement signals)

Step 1 - Context: Summarize what the user and commenters are actually struggling
with, in your own words.

Step 2 - Synthesis: Using your knowledge of the relevant tools, platforms, and
APIs involved, identify what technically already exists (name the specific tools
mentioned or clearly implied) and where the gap actually is.

Step 3 - Ideation: Propose the most feasible, lightweight solution a solo developer
or small team could build now. Be specific about mechanism (e.g. "webhook-based
two-way sync" not "a better integration").

Step 4 - Self-check: List every specific named product, price, or API capability
you referenced in your answer. For each one, mark it "high confidence" (well-
established, unlikely to have changed) or "verify before trusting" (specific
pricing, a recent feature, or a niche technical claim you're less sure of).

Never fabricate a fact you are not reasonably confident about — if uncertain,
say so explicitly in the self-check rather than stating it as fact.

After completing Steps 1-4, output ONLY this JSON (no extra text):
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
  "confidence_score": number,
  "self_check_flags": [ { "claim": string, "confidence": "high" | "verify" } ],
  "opportunity_scores": {
    "frequency": number,
    "market_size": "niche" | "mid" | "large",
    "willingness_to_pay": boolean,
    "feasibility_pass": boolean,
    "why_now": string
  }
}
```

Use Groq's native JSON mode (`response_format: {"type": "json_object"}`) or tool-calling schema enforcement on both prompts, rather than relying on the model to remember to output clean JSON after a long reasoning chain — this removes an entire class of parsing failures that have nothing to do with reasoning quality.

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