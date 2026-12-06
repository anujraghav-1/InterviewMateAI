"""
Run the same M3 benchmark cases against the M1 baseline and M3 final prompt.

Usage from the project root:
    python -m backend.benchmark.run_benchmark

Requires GEMINI_API_KEY in the project-root .env file.
The script records model outputs only. It does NOT invent human quality scores.
"""

import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

ROOT = Path(__file__).resolve().parents[2]
PROMPTS = ROOT / "backend" / "prompts"
CASES_FILE = ROOT / "backend" / "benchmark" / "test_cases.json"
OUTPUT_DIR = ROOT / "backend" / "benchmark" / "results"

load_dotenv(ROOT / ".env")


def render_prompt(template: str, case: dict) -> str:
    values = {
        "{question}": case["question"],
        "{topic}": case["topic"],
        "{difficulty}": case["difficulty"],
        "{answer}": case["answer"],
    }
    for placeholder, value in values.items():
        template = template.replace(placeholder, str(value))
    return template


def call_model(client, model_name, prompt):
    response = client.models.generate_content(
        model=model_name,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json"
        ),
    )
    if not response.text:
        raise ValueError("Gemini returned an empty response.")
    # Parse to confirm JSON validity; retain structured JSON in the output file.
    return json.loads(response.text)


def main():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise SystemExit(
            "GEMINI_API_KEY is missing. Add it to the project-root .env file."
        )

    model_name = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    baseline_path = PROMPTS / "baseline_m1.txt"
    final_path = PROMPTS / "final_m3.txt"

    for path in (baseline_path, final_path, CASES_FILE):
        if not path.exists():
            raise SystemExit(f"Required file not found: {path}")

    baseline_prompt = baseline_path.read_text(encoding="utf-8")
    final_prompt = final_path.read_text(encoding="utf-8")
    cases = json.loads(CASES_FILE.read_text(encoding="utf-8"))

    client = genai.Client(api_key=api_key)
    results = {
        "project": "InterviewMate AI",
        "benchmark": "M3 baseline-vs-final prompt comparison",
        "model": model_name,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "case_count": len(cases),
        "scoring_note": (
            "This file contains model outputs, not human-assigned quality scores. "
            "Review both outputs using the same evaluation rubric."
        ),
        "results": [],
    }

    for index, case in enumerate(cases, start=1):
        print(f"[{index}/{len(cases)}] Running {case['id']} - M1 baseline...")
        entry = {
            "id": case["id"],
            "topic": case["topic"],
            "difficulty": case["difficulty"],
            "question": case["question"],
            "candidate_answer": case["answer"],
        }
        try:
            entry["baseline_m1"] = call_model(
                client, model_name, render_prompt(baseline_prompt, case)
            )
        except Exception as exc:
            entry["baseline_m1_error"] = str(exc)

        # Small pause to reduce the chance of hitting request-rate limits.
        time.sleep(5)

        print(f"[{index}/{len(cases)}] Running {case['id']} - M3 final...")
        try:
            entry["final_m3"] = call_model(
                client, model_name, render_prompt(final_prompt, case)
            )
        except Exception as exc:
            entry["final_m3_error"] = str(exc)

        results["results"].append(entry)
        time.sleep(5)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = OUTPUT_DIR / f"m3_benchmark_{timestamp}.json"
    output_path.write_text(
        json.dumps(results, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print("\nBenchmark run finished.")
    print(f"Results saved to: {output_path.relative_to(ROOT)}")
    print("Next: review both outputs for every case and assign human scores consistently.")


if __name__ == "__main__":
    main()
