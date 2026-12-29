# Integration design (one page, no code)

How this plugs into an existing booking platform:

```
Booking platform --(1) nightly webhook: tomorrow's visits--> Agent service
Agent service    --(2) telephony API (Twilio/Exotel): call + DTMF + recording
Telephony        --(3) webhooks: answered / keypress / no-answer / recording URL
Agent service    --(4) STT -> LangGraph agents -> TTS reply
Agent service    --(5) REST: PATCH /visits/{id} {status, slot, details}
Agent service    --(6) webhook: human_handoff {visit, reason, transcript}
Ops dashboard    <--(7) schedule + handoff queue
```

**APIs**
- `POST /agent/run-day {date}` - start confirmation calls for a date (idempotent per visit).
- `PATCH /visits/{id}` - write back confirmed/cancelled/rescheduled + extracted details.
- `GET /schedule?date=` - final technician schedule with reasons.
- Telephony provider API for outbound calls, DTMF capture, recording, opt-out suppression list.

**Webhooks (inbound)**
- `call.answered`, `call.keypress`, `call.no_answer`, `call.completed` (recording URL).
- Verify provider signature; store raw event first, process async, dedupe on provider call id.

**Database tables**
- PostgreSQL: `technicians`, `customers` (with `do_not_call`), `visits`
  (`UNIQUE(technician_id, visit_date, slot)` prevents double-booking),
  `waiting_list`, `call_responses` (every keypress incl. wrong key / no answer).
- MongoDB: `call_documents` - transcript, extracted JSON, decision log, handoff reason.
- Why split: schedule data is relational and must never double-book, so it
  needs constraints/transactions; transcripts and agent logs are variable-shape
  documents that are only read whole, so a document store fits.

**Failure handling**
- No answer: retry once after 2 hours, slot held; second failure -> human call list.
- Wrong key twice: human handoff. STT/LLM timeout: fall back to keypress-only flow.
- Webhook retries: idempotency keys; status writes are last-write-wins per visit with version check.
- Provider outage: queue calls with backoff; never call outside 9 AM-8 PM; opt-outs checked before every dial.
- Unknown FAQ answer: agent says it does not know and hands off - never invents a price.
- Urgent keywords (burning/smoke/spark): safety script + immediate human escalation.
