// MongoDB: flexible per-call documents (transcript, extracted JSON, decision log).
// One saved document (shape; full examples in output/mongo_call_documents.json):
db.call_documents.insertOne({
  visit_id: "V05",
  customer: "Sunita Rao",
  transcript: [
    { speaker: "agent", text: "Namaste Sunita Rao, ... Press 1 to confirm..." },
    { speaker: "customer", text: "[keypress: 1]" },
    { speaker: "customer", text: "Geyser se burning smell aa rahi hai, near Lake View." }
  ],
  extracted_json: { appliance: "geyser", problem: "burning smell reported",
                    landmark: "Lake View", preferred_slot: null, urgent: true, language: "hi" },
  outcome: "confirmed",
  needs_human: true,
  human_reason: "Urgent safety issue: burning smell",
  decision_log: ["Burning smell: safety advice given, escalated to human as urgent, priority slot."]
});

// Demo query: all cases sent to a human
db.call_documents.find({ needs_human: true },
                       { visit_id: 1, customer: 1, human_reason: 1, _id: 0 });
