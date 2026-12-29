"""Interactive voice demo: the agent speaks (ElevenLabs), you answer by
keypress + typed/recorded reply, the graph decides.

    ELEVENLABS_API_KEY=... python voice_demo.py
    python voice_demo.py            # text fallback, same flow
"""
import os

from app.graph import build_graph
from app.mock_data import VISITS
from app.voice import speak, transcribe


def main():
    visit = VISITS[0]
    print(f"Calling {visit['customer']} about the {visit['appliance']} visit, {visit['slot']}...")
    speak(f"Namaste {visit['customer']}, this is Shramii repairs. Your {visit['appliance']} "
          f"visit is tomorrow {visit['slot']}. Press 1 to confirm tomorrow's visit, "
          f"2 to cancel, 3 to reschedule.")
    keypress = input("Customer presses (1/2/3, Enter = no answer): ").strip() or None
    reply = ""
    if keypress in ("1", "3"):
        speak("Please tell me the appliance problem, a nearby landmark, and your preferred time slot.")
        audio = input("Path to customer recording (Enter to type instead): ").strip()
        reply = transcribe(audio) if audio and os.path.isfile(audio) else (audio or input("Customer says: "))
    question = input("Customer question for FAQ (Enter to skip): ").strip() or None

    state = build_graph().invoke({
        "visit": visit, "keypress": keypress, "reply_text": reply,
        "question": question, "transcript": [], "decisions": [], "needs_human": False,
    })
    speak(state["agent_message"])
    print("\nOutcome:", state["outcome"])
    print("Extracted JSON:", state.get("details", {}))
    print("Needs human:", state.get("needs_human"), state.get("human_reason") or "")
    print("Decision log:")
    for d in state["decisions"]:
        print(" -", d)


if __name__ == "__main__":
    main()
