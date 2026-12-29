"""Text simulation demo (telephony is optional per the brief).

Runs the 8 required test cases through the LangGraph, saves every call
response (PostgreSQL-shaped) and transcript/JSON/decision log
(MongoDB-shaped), then prints tomorrow's technician schedule.

LangSmith: set LANGSMITH_API_KEY + LANGCHAIN_TRACING_V2=true and every node
is traced automatically; share the run links from smith.langchain.com.
Without a key, local trace files are written to output/ instead.
"""
import json
from pathlib import Path

from app.db import Store
from app.graph import build_graph, build_schedule
from app.mock_data import VISITS

OUT = Path(__file__).parent / "output"

TEST_CASES = [
    {"case": 1, "behaviour": "Presses 7", "visit": VISITS[0], "keypress": "7", "reply_text": ""},
    {"case": 2, "behaviour": "Does not answer", "visit": VISITS[1], "keypress": None, "reply_text": ""},
    {"case": 3, "behaviour": "Presses 1, then says 'Actually, I will not be home'",
     "visit": VISITS[2], "keypress": "1", "reply_text": "Actually, I will not be home tomorrow."},
    {"case": 4, "behaviour": "Says 'Come sometime after lunch, maybe'",
     "visit": VISITS[3], "keypress": "3", "reply_text": "Come sometime after lunch, maybe. Washing machine leak hai, near City Mall."},
    {"case": 5, "behaviour": "Asks for a slot that is already full",
     "visit": VISITS[6], "keypress": "3", "reply_text": "Fridge thanda nahi kar raha, near MG Road. 9 baje aa jao."},
    {"case": 6, "behaviour": "Reports a burning smell from the appliance",
     "visit": VISITS[4], "keypress": "1", "reply_text": "Geyser se burning smell aa rahi hai, near Lake View."},
    {"case": 7, "behaviour": "Asks 'How much will the repair cost?' (agent does not know)",
     "visit": VISITS[5], "keypress": "1", "reply_text": "Microwave band hai, near Station Road.",
     "question": "How much will the repair cost?"},
    {"case": 8, "behaviour": "Says 'Do not call me again'",
     "visit": VISITS[7], "keypress": "1", "reply_text": "Do not call me again."},
]


def main():
    graph = build_graph()
    store = Store()
    results, outcomes = [], {}

    for tc in TEST_CASES:
        state = graph.invoke({
            "visit": tc["visit"], "keypress": tc["keypress"],
            "reply_text": tc["reply_text"], "question": tc.get("question"),
            "transcript": [], "decisions": [], "needs_human": False,
        })
        outcomes[tc["visit"]["visit_id"]] = state["outcome"]
        store.save_call_response(tc["visit"]["visit_id"], tc["keypress"], state["outcome"])
        store.save_document({
            "visit_id": tc["visit"]["visit_id"], "customer": tc["visit"]["customer"],
            "transcript": state["transcript"], "extracted_json": state.get("details", {}),
            "outcome": state["outcome"], "needs_human": state.get("needs_human", False),
            "human_reason": state.get("human_reason"), "decision_log": state["decisions"],
        })
        results.append({
            "case": tc["case"], "behaviour": tc["behaviour"], "outcome": state["outcome"],
            "agent_message": state["agent_message"], "details": state.get("details", {}),
            "needs_human": state.get("needs_human", False),
            "human_reason": state.get("human_reason"), "decisions": state["decisions"],
            "transcript": state["transcript"],
        })
        print(f"Case {tc['case']}: {tc['behaviour']}\n  -> {state['outcome']}: {state['agent_message']}\n")

    # Remaining visits (V09, V10) confirm normally in the full-day simulation.
    outcomes.setdefault("V09", "confirmed")
    outcomes.setdefault("V10", "confirmed")
    schedule = build_schedule(outcomes)

    print("Tomorrow's schedule by technician:")
    for row in sorted(schedule, key=lambda r: (r["technician"], r["slot"])):
        print(f"  {row['technician']} {row['slot']}  {row['customer']:<14} "
              f"{row['appliance']:<16} {row['status']:<28} {row['reason']}")

    OUT.mkdir(exist_ok=True)
    (OUT / "test_case_results.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    (OUT / "final_schedule.json").write_text(
        json.dumps(schedule, indent=2, ensure_ascii=False), encoding="utf-8")
    # Local stand-ins for the two LangSmith traces (successful + failed/handoff)
    (OUT / "trace_successful_case3.json").write_text(
        json.dumps(results[2], indent=2, ensure_ascii=False), encoding="utf-8")
    (OUT / "trace_handoff_case7.json").write_text(
        json.dumps(results[6], indent=2, ensure_ascii=False), encoding="utf-8")
    store.dump()
    print("\nWrote output/test_case_results.json, output/final_schedule.json, "
          "output/postgres_call_responses.json, output/mongo_call_documents.json")


if __name__ == "__main__":
    main()
