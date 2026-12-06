
import json
import os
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

    return json.loads(response.text)


def call_with_retry(client, model_name, prompt, label):
    for attempt in range(1, 4):
        try:
            print(f"{label} — attempt {attempt}/3")
            return call_model(client, model_name, prompt)

        except Exception as exc:
            print(f"Error: {exc}")

            if attempt == 3:
                print(f"{label} failed after 3 attempts.")
                return None, str(exc)

            error_text = str(exc)

            if "429" in error_text:
                wait_time = 60
            else:
                wait_time = 25

            print(f"Waiting {wait_time} seconds before retrying...")
            time.sleep(wait_time)


def main():
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise SystemExit(
            "GEMINI_API_KEY is missing. Check your project-root .env file."
        )

    model_name = os.getenv(
        "GEMINI_MODEL", "gemini-3.5-flash-lite"
    )

    baseline_path = PROMPTS / "baseline_m1.txt"
    final_path = PROMPTS / "final_m3.txt"

    for path in (baseline_path, final_path, CASES_FILE):
        if not path.exists():
            raise SystemExit(f"Required file not found: {path}")

    baseline_prompt = baseline_path.read_text(encoding="utf-8")
    final_prompt = final_path.read_text(encoding="utf-8")
    cases = json.loads(CASES_FILE.read_text(encoding="utf-8"))

    case_lookup = {case["id"]: case for case in cases}

    # Only the two missing evaluations are selected.
    tasks = [
        ("M3-02", "baseline_m1", baseline_prompt),
        ("M3-10", "final_m3", final_prompt),
    ]

    client = genai.Client(api_key=api_key)

    results = {
        "project": "InterviewMate AI",
        "benchmark": "M3 missing evaluation retries",
        "model": model_name,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "case_count": len(tasks),
        "scoring_note": (
            "Contains model outputs only, not human-assigned quality scores."
        ),
        "results": [],
    }

    for index, (case_id, prompt_key, prompt_template) in enumerate(
        tasks, start=1
    ):
        case = case_lookup[case_id]

        print(f"\n[{index}/2] Running {case_id} — {prompt_key}")

        entry = {
            "id": case["id"],
            "topic": case["topic"],
            "difficulty": case["difficulty"],
            "question": case["question"],
            "candidate_answer": case["answer"],
        }

        output = call_with_retry(
            client,
            model_name,
            render_prompt(prompt_template, case),
            f"{case_id} {prompt_key}",
        )

        if isinstance(output, tuple):
            entry[f"{prompt_key}_error"] = output[1]
        else:
            entry[prompt_key] = output

        results["results"].append(entry)

        # Keep a gap between the two separate evaluations.
        if index < len(tasks):
            print("Waiting 20 seconds before the next evaluation...")
            time.sleep(20)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = OUTPUT_DIR / f"m3_missing_retries_{timestamp}.json"

    output_path.write_text(
        json.dumps(results, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print("\nRetry run finished.")
    print(f"Results saved to: {output_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
