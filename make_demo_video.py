"""Build a captioned demo video from the real run output (output/*.json)."""
import json
import subprocess
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).parent
OUT = ROOT / "output"
FONT = "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"
BOLD = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"


def slide(title, body, path):
    img = Image.new("RGB", (1280, 720), (18, 24, 38))
    d = ImageDraw.Draw(img)
    d.text((60, 45), title, font=ImageFont.truetype(BOLD, 44), fill=(120, 200, 255))
    y = 140
    for line in body.split("\n"):
        for wrapped in textwrap.wrap(line, 62) or [""]:
            d.text((60, y), wrapped, font=ImageFont.truetype(FONT, 30), fill=(235, 240, 250))
            y += 42
    img.save(path)


def main():
    results = json.loads((OUT / "test_case_results.json").read_text())
    schedule = json.loads((OUT / "final_schedule.json").read_text())
    slides = [
        ("Voice AI Agent - Shramii Assignment",
         "Anshul Agrawal\n\nLangGraph: calling agent -> detail agent -> decision agent\n"
         "LangChain extraction (Hindi/English -> JSON), RAG over FAQ,\n"
         "PostgreSQL for schedule, MongoDB for transcripts.\nMock data: 10 visits, 3 technicians, 4 waiting."),
    ]
    for r in results:
        slides.append((f"Test case {r['case']}: {r['behaviour']}",
                       f"Outcome: {r['outcome']}\nAgent: {r['agent_message']}\n"
                       f"Human handoff: {r['needs_human']}"
                       + (f" ({r['human_reason']})" if r["human_reason"] else "")
                       + "\nReason: " + " ".join(r["decisions"][-2:])))
    sched = "\n".join(f"{s['technician']} {s['slot']} {s['customer']} - {s['status']}"
                      for s in schedule if s["status"] in ("confirmed", "waitlist_promoted"))
    slides.append(("Tomorrow's schedule", sched +
                   "\n\nFreed slots filled from waiting list by skill.\n"
                   "UNIQUE(technician, date, slot) prevents double-booking."))
    slides.append(("Thank you",
                   "Repo: README + setup, flow diagram, integration design,\n"
                   "8 test-case results, JSONL samples, trace files.\n"
                   "Happy to explain every part in the 20-minute review."))

    tmp = OUT / "slides"
    tmp.mkdir(exist_ok=True)
    listing = []
    for i, (title, body) in enumerate(slides):
        p = tmp / f"slide_{i:02d}.png"
        slide(title, body, p)
        listing.append(f"file '{p}'\nduration {14 if i else 18}")
    listing.append(f"file '{tmp}/slide_{len(slides)-1:02d}.png'")
    (tmp / "list.txt").write_text("\n".join(listing))
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(tmp / "list.txt"),
                    "-vf", "fps=30,format=yuv420p", "-c:v", "libx264",
                    str(OUT / "demo_video.mp4")], check=True, capture_output=True)
    print("Wrote output/demo_video.mp4")


if __name__ == "__main__":
    main()
