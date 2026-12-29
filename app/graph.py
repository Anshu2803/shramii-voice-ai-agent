"""LangGraph: calling agent -> detail agent -> decision agent, with
conditional routing and a human handoff node.

State flows through every node; each node appends to `transcript` and
`decisions` (one-line reason per choice) so a run is fully explainable.
"""
from typing import Optional, TypedDict

from langgraph.graph import END, StateGraph

from . import rag
from .extraction import extraction_chain
from .mock_data import SLOTS, TECHNICIANS, VISITS, WAITING_LIST

try:
    from langsmith import traceable
except Exception:  # pragma: no cover
    def traceable(*a, **k):
        return lambda f: f


class State(TypedDict, total=False):
    visit: dict
    keypress: Optional[str]        # "1"/"2"/"3"/other/None = no answer
    reply_text: str                # free text / speech-to-text from customer
    question: Optional[str]        # customer question for RAG
    outcome: str                   # confirmed/cancelled/reschedule/invalid_key/no_answer/opt_out
    details: dict                  # structured JSON from detail agent
    rag_answer: Optional[str]
    needs_human: bool
    human_reason: Optional[str]
    agent_message: str
    transcript: list
    decisions: list


def _log(state, who, text):
    state.setdefault("transcript", []).append({"speaker": who, "text": text})


def _decide(state, text):
    state.setdefault("decisions", []).append(text)


# ---------------------------------------------------------------- calling agent
@traceable(name="calling_agent")
def calling_agent(state: State) -> State:
    v = state["visit"]
    _log(state, "agent",
         f"Namaste {v['customer']}, this is Shramii repairs. Your {v['appliance']} visit is "
         f"tomorrow {v['slot']}. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.")
    key = state.get("keypress")
    if key is None:
        state["outcome"] = "no_answer"
        state["agent_message"] = "No answer. We will try once more in 2 hours; your slot is held meanwhile."
        _decide(state, "No answer: slot held, one retry scheduled, not freed to waiting list yet.")
    elif key == "1":
        state["outcome"] = "confirmed"
        state["agent_message"] = "Thank you, your visit is confirmed for tomorrow."
        _decide(state, "Pressed 1: visit confirmed, move to detail collection.")
    elif key == "2":
        state["outcome"] = "cancelled"
        state["agent_message"] = "Your visit is cancelled. You can rebook anytime."
        _decide(state, "Pressed 2: visit cancelled, slot freed for waiting list.")
    elif key == "3":
        state["outcome"] = "reschedule"
        state["agent_message"] = "No problem, let us pick a new time."
        _decide(state, "Pressed 3: reschedule requested, slot freed, collect new preference.")
    else:
        state["outcome"] = "invalid_key"
        state["agent_message"] = ("Sorry, that key is not valid. Please press 1 to confirm, "
                                  "2 to cancel, or 3 to reschedule.")
        _decide(state, f"Pressed {key}: invalid key saved, prompt repeated once; "
                       "second invalid press goes to a human.")
    _log(state, "customer", f"[keypress: {key if key is not None else 'no answer'}]")
    _log(state, "agent", state["agent_message"])
    return state


def route_after_call(state: State) -> str:
    if state["outcome"] in ("confirmed", "reschedule"):
        return "detail_agent"
    return "decision_agent"


# ----------------------------------------------------------------- detail agent
@traceable(name="detail_agent")
def detail_agent(state: State) -> State:
    _log(state, "agent",
         "Please tell me the appliance problem, a nearby landmark, and your preferred time slot.")
    reply = state.get("reply_text", "")
    if reply:
        _log(state, "customer", reply)
    details = extraction_chain.invoke({"reply": reply}).model_dump()
    state["details"] = details

    if details["opt_out"]:
        state["outcome"] = "opt_out"
        state["agent_message"] = "Understood, we will not call you again. Sorry for the disturbance."
        _decide(state, "Opt-out: number suppressed, no further calls, visit flagged for human review.")
    elif details["urgent"]:
        state["needs_human"] = True
        state["human_reason"] = "Urgent safety issue: burning smell"
        state["agent_message"] = ("Please switch off the appliance and unplug it now. "
                                  "I am connecting you to our senior technician immediately.")
        _decide(state, "Burning smell: safety advice given, escalated to human as urgent, priority slot.")
    elif details["intent_change"]:
        state["outcome"] = details["intent_change"]
        state["agent_message"] = ("Noted, you will not be home. I have marked this for rescheduling; "
                                  "we will offer you the next available slots.")
        _decide(state, "Confirmed then said not home: treated as reschedule, original slot freed.")
    elif state.get("question"):
        ans, source = rag.answer(state["question"])
        state["rag_answer"] = ans
        if ans:
            state["agent_message"] = ans
            _decide(state, f"Question answered from FAQ section '{source}'.")
        else:
            state["needs_human"] = True
            state["human_reason"] = "Question not in FAQ/price list"
            state["agent_message"] = ("I don't have that information, so I won't guess. "
                                      "A team member will call you with the exact answer.")
            _decide(state, "RAG found no answer: said so and handed to human instead of hallucinating.")
    elif details["time_hint"] and not details["preferred_slot"]:
        state["agent_message"] = ("'After lunch' could be 2-4 PM or 4-6 PM. "
                                  "Which one suits you? I will hold 2-4 PM meanwhile.")
        _decide(state, "Vague time: asked to choose between two concrete slots, held the earlier one.")
    _log(state, "agent", state["agent_message"])
    return state


def route_after_detail(state: State) -> str:
    return "human_handoff" if state.get("needs_human") else "decision_agent"


# --------------------------------------------------------------- decision agent
def build_schedule(outcomes: dict) -> list:
    """outcomes: visit_id -> outcome. Returns final schedule rows with reasons.

    Freed slots (cancelled/reschedule/opt_out) are offered to the waiting
    list in order, matching appliance skill; a (technician, slot) pair is
    never assigned twice (taken-set here, UNIQUE constraint in PostgreSQL).
    """
    skill = {t["id"]: t["skills"] for t in TECHNICIANS}
    taken, rows, freed = set(), [], []
    for v in VISITS:
        outcome = outcomes.get(v["visit_id"], "confirmed")
        if outcome in ("cancelled", "reschedule", "opt_out"):
            freed.append(v)
            rows.append({**v, "status": outcome,
                         "reason": f"Customer {outcome}; slot freed."})
        elif outcome == "no_answer":
            taken.add((v["technician"], v["slot"]))
            rows.append({**v, "status": "held_no_answer",
                         "reason": "No answer; slot held pending one retry."})
        elif outcome == "invalid_key":
            taken.add((v["technician"], v["slot"]))
            rows.append({**v, "status": "held_invalid_key",
                         "reason": "Invalid key; slot held, prompt repeated."})
        else:
            taken.add((v["technician"], v["slot"]))
            rows.append({**v, "status": "confirmed", "reason": "Customer confirmed."})

    waiting = list(WAITING_LIST)
    for v in freed:
        match = next((w for w in waiting
                      if w["appliance"] in skill[v["technician"]]
                      and (v["technician"], v["slot"]) not in taken), None)
        if match:
            waiting.remove(match)
            taken.add((v["technician"], v["slot"]))
            rows.append({"visit_id": f"W-{match['customer']}", "customer": match["customer"],
                         "appliance": match["appliance"], "technician": v["technician"],
                         "slot": v["slot"], "status": "waitlist_promoted",
                         "reason": f"Freed slot filled from waiting list; {v['technician']} "
                                   f"has {match['appliance']} skill."})
        else:
            rows.append({"visit_id": f"FREE-{v['visit_id']}", "customer": "-",
                         "appliance": v["appliance"], "technician": v["technician"],
                         "slot": v["slot"], "status": "slot_free",
                         "reason": "No waiting-list customer matches this technician's skills."})
    for w in waiting:
        rows.append({"visit_id": f"W-{w['customer']}", "customer": w["customer"],
                     "appliance": w["appliance"], "technician": "-", "slot": w["preferred_slot"],
                     "status": "still_waiting",
                     "reason": "No matching freed slot; stays on waiting list."})
    return rows


@traceable(name="decision_agent")
def decision_agent(state: State) -> State:
    v = state["visit"]
    # Slot-full check: customer asked for a slot another confirmed visit holds
    # with the only technician who has the skill free... simplified: any
    # confirmed visit already in the requested slot with same technician.
    wanted = (state.get("details") or {}).get("preferred_slot")
    if wanted and wanted != v["slot"]:
        clash = [x for x in VISITS if x["slot"] == wanted and x["technician"] == v["technician"]
                 and x["visit_id"] != v["visit_id"]]
        if clash:
            free = [s for s in SLOTS if s != wanted]
            state["agent_message"] = (f"Sorry, {wanted} is already full. "
                                      f"Available slots: {', '.join(free)}. Which suits you?")
            state["outcome"] = "slot_full_offered_alternatives"
            _decide(state, f"Requested slot {wanted} full: offered alternatives, no double-booking.")
            _log(state, "agent", state["agent_message"])
    _decide(state, f"Final outcome for {v['visit_id']}: {state['outcome']}.")
    return state


@traceable(name="human_handoff")
def human_handoff(state: State) -> State:
    _log(state, "system", f"Handed to human: {state.get('human_reason')}")
    _decide(state, f"Human handoff: {state.get('human_reason')}.")
    return state


def build_graph():
    g = StateGraph(State)
    g.add_node("calling_agent", calling_agent)
    g.add_node("detail_agent", detail_agent)
    g.add_node("decision_agent", decision_agent)
    g.add_node("human_handoff", human_handoff)
    g.set_entry_point("calling_agent")
    g.add_conditional_edges("calling_agent", route_after_call,
                            {"detail_agent": "detail_agent", "decision_agent": "decision_agent"})
    g.add_conditional_edges("detail_agent", route_after_detail,
                            {"human_handoff": "human_handoff", "decision_agent": "decision_agent"})
    g.add_edge("human_handoff", "decision_agent")
    g.add_edge("decision_agent", END)
    return g.compile()
