Subject: Re: Shramii AI/ML Internship: Your 2-Day Assignment

Hi Team Shramii,

Thank you for the assignment. Here is my submission for the Voice AI Agent task.

Full name: Anshul Agrawal
Code repository: <paste your GitHub repo link>
Demo video (3 minutes): <paste video link or attach demo_video.mp4>
LangSmith traces: <paste two trace links, or see output/trace_*.json in the repo>

What is inside:
- LangGraph flow connecting the calling, detail and decision agents, with
  conditional routing and a human handoff node.
- LangChain extraction turning Hindi/English replies into structured JSON.
- RAG over a short FAQ/price list; unknown answers go to a human instead of
  being guessed.
- PostgreSQL schema for customers/visits/technicians/waiting list/call
  responses/schedule (UNIQUE constraint prevents double-booking), and
  MongoDB documents for transcripts, extracted JSON and decision logs.
- Results for all 8 test cases, 10 JSONL fine-tuning samples, flow diagram,
  and the one-page integration design - all in the repo README and docs/.

I can explain every part of the work in the 20-minute review.

Best regards,
Anshul Agrawal
