# Voice AI Agent - Shramii AI/ML Intern Assignment

**Anshul Agrawal**

A small agent system that calls tomorrow's repair customers, confirms the
visit, collects details, and builds the technician schedule. Mock data only:
10 visits, 3 technicians, 4 customers on the waiting list. Text simulation
(no telephony account needed), as allowed in the brief.

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python run_demo.py
```

That runs all 8 required test cases and prints tomorrow's schedule.
Outputs land in `output/` (test-case results, final schedule, database-shaped
records, trace files).

Optional, for the real databases:

```bash
docker compose up -d
DATABASE_URL=postgresql://shramii:shramii@localhost:5432/shramii \
MONGO_URL=mongodb://localhost:27017 python run_demo.py
```

Optional LangSmith tracing: set `LANGSMITH_API_KEY` and
`LANGCHAIN_TRACING_V2=true`; every graph node is `@traceable`, so runs appear
at smith.langchain.com to share. Without a key, `output/trace_*.json` holds a
successful run (case 3) and a human-handoff run (case 7).

## How it works

LangGraph connects three agents with shared state and conditional routing
(see `docs/flow_diagram.md`):

1. **Calling agent** (`app/graph.py`) - "Press 1 to confirm tomorrow's visit,
   2 to cancel, 3 to reschedule." Every response is saved, including wrong
   keys and no answer.
2. **Detail agent** (`app/extraction.py`) - asks problem, landmark and
   preferred slot; Hindi/English free text becomes structured JSON via a
   LangChain `PromptTemplate | model` chain with a Pydantic output schema.
   The model is a deterministic mock so the demo runs offline; swap in
   `ChatOpenAI(...).with_structured_output(VisitDetails)` for a real LLM.
   Customer questions are answered by RAG over `data/faq.md`
   (`app/rag.py`); if the answer is not there, the agent says so and hands
   off to a human instead of guessing.
3. **Decision agent** (`build_schedule`) - builds tomorrow's schedule, fills
   freed slots from the waiting list by technician skill, sends urgent or
   unclear cases to a human, and gives a one-line reason for every choice.

## Databases - why two

- **PostgreSQL** (`db/schema.sql`): customers, visits, technicians, waiting
  list, call responses, final schedule. This data is relational and must
  stay consistent - `UNIQUE (technician_id, visit_date, slot)` makes
  double-booking a technician slot impossible. Demo query in the schema file
  lists tomorrow's schedule by technician.
- **MongoDB** (`db/mongo_queries.js`): call transcripts, extracted JSON and
  decision logs. Their shape varies per call and they are read whole, so a
  document store fits. Demo query finds all cases sent to a human.

## Test cases

All 8 cases from the brief run in `run_demo.py`; results with transcripts and
decision logs are in `output/test_case_results.json`. In short: wrong key ->
reprompt; no answer -> slot held + retry; confirm-then-not-home ->
reschedule; vague "after lunch" -> choose between two concrete slots; full
slot -> alternatives offered, no double-booking; burning smell -> safety
advice + urgent human handoff; unknown repair cost -> "I don't know" +
human; "do not call again" -> opt-out, number suppressed.

`data/finetuning_samples.jsonl` has 10 Hindi/English -> JSON training
examples (no training required).

## Docs

- `docs/flow_diagram.md` - agent flow
- `docs/integration_design.md` - one-page integration design (APIs, webhooks,
  tables, failure handling)

## Voice (ElevenLabs)

The brief allows a text simulation, but the voice layer is included:
`app/voice.py` uses ElevenLabs multilingual TTS for agent speech and Scribe
STT for customer replies (Hindi/English). Run the interactive demo with:

```bash
ELEVENLABS_API_KEY=... python voice_demo.py
```

Without a key it falls back to text, same graph and decisions. For real
phone calls, put Twilio/Exotel in front: their webhooks supply the keypress
and recording, this service supplies the spoken reply (see
`docs/integration_design.md`).
