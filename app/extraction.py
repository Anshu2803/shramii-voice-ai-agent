"""Detail-agent extraction: Hindi/English free text -> structured JSON.

LangChain pieces used:
- PromptTemplate: the extraction prompt (also used with a real chat model).
- RunnableLambda: a deterministic mock model so the demo runs offline with
  no API key. Swap `mock_model` for ChatOpenAI(...).with_structured_output(
  VisitDetails) and nothing else changes.
- Pydantic schema: the structured-output contract.
"""
import re
from typing import Optional

from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnableLambda
from pydantic import BaseModel, Field

try:  # LangSmith tracing is on when LANGSMITH_API_KEY / LANGCHAIN_TRACING_V2 set
    from langsmith import traceable
except Exception:  # pragma: no cover
    def traceable(*a, **k):
        return lambda f: f


class VisitDetails(BaseModel):
    appliance: Optional[str] = Field(default=None, description="fridge/ac/tv/washing_machine/geyser/microwave")
    problem: Optional[str] = None
    landmark: Optional[str] = None
    preferred_slot: Optional[str] = Field(default=None, description="one of the 4 slots, else null")
    time_hint: Optional[str] = Field(default=None, description="vague hint like 'after lunch' when no exact slot")
    intent_change: Optional[str] = Field(default=None, description="cancel/reschedule if the customer changed their mind")
    urgent: bool = False
    opt_out: bool = False
    language: str = "en"


PROMPT = PromptTemplate.from_template(
    "Extract visit details from this customer reply (Hindi or English) as JSON "
    "with fields appliance, problem, landmark, preferred_slot, time_hint, "
    "intent_change, urgent, opt_out, language. Use null when not stated; "
    "never guess a slot from a vague hint.\nReply: {reply}"
)

APPLIANCES = {
    "fridge": ["fridge", "refrigerator", "फ्रिज"],
    "ac": ["ac", "air conditioner", "एसी"],
    "tv": ["tv", "television", "टीवी"],
    "washing_machine": ["washing machine", "washer", "वॉशिंग मशीन"],
    "geyser": ["geyser", "water heater", "गीजर"],
    "microwave": ["microwave", "माइक्रोवेव"],
}
SLOT_WORDS = {
    "09:00-11:00": ["9", "9 baje", "subah 9", "morning 9"],
    "11:00-13:00": ["11", "11 baje"],
    "14:00-16:00": ["2 baje", "2 pm", "14:00", "dopahar 2"],
    "16:00-18:00": ["4 baje", "4 pm", "16:00", "shaam 4", "evening 4"],
}
URGENT_WORDS = ["burning", "smell", "smoke", "spark", "jalne", "dhuaan", "धुआं", "जलने"]


@traceable(name="mock_model_extract")
def _mock_model(prompt_value) -> VisitDetails:
    reply = str(prompt_value).split("Reply:", 1)[-1].strip()
    low = reply.lower()
    d = VisitDetails(language="hi" if re.search(r"[\u0900-\u097F]|baje|nahi|ghar|paas", low) else "en")

    for name, words in APPLIANCES.items():
        if any(w in low for w in words):
            d.appliance = name
            break
    m = re.search(r"(?:near|paas|पास|landmark[: ]+)\s+([A-Za-z ]{3,30})", reply, re.I)
    if m:
        d.landmark = m.group(1).strip(" .,")
    for slot, words in SLOT_WORDS.items():
        if any(w in low for w in words):
            d.preferred_slot = slot
            break
    if d.preferred_slot is None and any(w in low for w in ["after lunch", "lunch ke baad", "sometime", "kabhi bhi"]):
        d.time_hint = "after lunch (vague)"
    if any(w in low for w in ["not be home", "ghar par nahi", "ghar pe nahi", "नहीं रहूंगा", "नहीं रहूँगा"]):
        d.intent_change = "reschedule"
    elif any(w in low for w in ["cancel", "band karo", "mat aao"]):
        d.intent_change = "cancel"
    if any(w in low for w in URGENT_WORDS):
        d.urgent = True
        d.problem = "burning smell reported"
    if any(w in low for w in ["do not call", "don't call", "call mat karo", "फोन मत"]):
        d.opt_out = True
    if d.problem is None and any(w in low for w in ["not cooling", "thanda nahi", "leak", "paani", "noise", "awaaz", "band hai", "not working"]):
        d.problem = reply
    return d


# LangChain chain: prompt | model -> structured VisitDetails
extraction_chain = PROMPT | RunnableLambda(_mock_model)
