"""Real phone-call server (Twilio) for the voice agent.

Twilio calls this webhook when the call connects / the customer presses a
key / speaks. We answer with TwiML: ElevenLabs audio for the agent voice,
<Gather> for keypress + speech, then run the same LangGraph brain.

Setup:
    pip install flask twilio
    ELEVENLABS_API_KEY=... PUBLIC_URL=https://your-ngrok-url python twilio_server.py
    # expose locally:  ngrok http 5000
    # Twilio console -> your trial number -> Voice webhook:
    #   https://your-ngrok-url/voice   (HTTP POST)
    # Then call your Twilio number from your own phone, or trigger an
    # outbound call to your own verified number from the Twilio console.
"""
import os

from flask import Flask, request, send_from_directory
from twilio.twiml.voice_response import Gather, VoiceResponse

from app.graph import build_graph
from app.mock_data import VISITS
from app.voice import speak

app = Flask(__name__)
PUBLIC_URL = os.getenv("PUBLIC_URL", "").rstrip("/")


def agent_audio_url(text: str, name: str) -> str:
    path = speak(text, out_path=f"output/{name}.mp3")
    return f"{PUBLIC_URL}/audio/{os.path.basename(path)}" if path else ""


@app.route("/audio/<path:filename>")
def audio(filename):
    return send_from_directory("output", filename)


@app.route("/voice", methods=["POST"])
def voice():
    visit = VISITS[0]
    resp = VoiceResponse()
    gather = Gather(num_digits=1, action="/keypress", method="POST", timeout=10)
    url = agent_audio_url(
        f"Namaste {visit['customer']}, this is Shramii repairs. Your "
        f"{visit['appliance']} visit is tomorrow {visit['slot']}. Press 1 to "
        f"confirm tomorrow's visit, 2 to cancel, 3 to reschedule.", "prompt")
    gather.play(url) if url else gather.say("Press 1 to confirm, 2 to cancel, 3 to reschedule.")
    resp.append(gather)
    resp.redirect("/no-answer")
    return str(resp), 200, {"Content-Type": "text/xml"}


@app.route("/keypress", methods=["POST"])
def keypress():
    digit = request.form.get("Digits", "")
    resp = VoiceResponse()
    if digit in ("1", "3"):
        gather = Gather(input="speech", action=f"/reply?digit={digit}",
                        method="POST", language="hi-IN", speech_timeout="auto")
        url = agent_audio_url(
            "Please tell me the appliance problem, a nearby landmark, and "
            "your preferred time slot.", "ask_details")
        gather.play(url) if url else gather.say("Please tell me the problem, landmark and preferred slot.")
        resp.append(gather)
    else:
        state = build_graph().invoke({
            "visit": VISITS[0], "keypress": digit or None, "reply_text": "",
            "question": None, "transcript": [], "decisions": [], "needs_human": False})
        url = agent_audio_url(state["agent_message"], "result")
        resp.play(url) if url else resp.say(state["agent_message"])
    return str(resp), 200, {"Content-Type": "text/xml"}


@app.route("/reply", methods=["POST"])
def reply():
    state = build_graph().invoke({
        "visit": VISITS[0], "keypress": request.args.get("digit"),
        "reply_text": request.form.get("SpeechResult", ""),
        "question": None, "transcript": [], "decisions": [], "needs_human": False})
    resp = VoiceResponse()
    url = agent_audio_url(state["agent_message"], "result")
    resp.play(url) if url else resp.say(state["agent_message"])
    print("Outcome:", state["outcome"], "| Details:", state.get("details", {}),
          "| Human:", state.get("needs_human"))
    return str(resp), 200, {"Content-Type": "text/xml"}


@app.route("/no-answer", methods=["POST"])
def no_answer():
    state = build_graph().invoke({
        "visit": VISITS[0], "keypress": None, "reply_text": "",
        "question": None, "transcript": [], "decisions": [], "needs_human": False})
    print("No answer recorded:", state["outcome"])
    return str(VoiceResponse()), 200, {"Content-Type": "text/xml"}


if __name__ == "__main__":
    app.run(port=5000)
