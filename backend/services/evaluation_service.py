import os
import json
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types


BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")


def evaluate_answer(question, topic, difficulty, answer):
    api_key = os.getenv("GEMINI_API_KEY")
    model_name = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

    if not api_key:
        raise ValueError("GEMINI_API_KEY is missing.")

    # M3 final prompt. The old evaluation_v1.txt is retained as the M2 prompt record.
    prompt_path = BASE_DIR / "backend" / "prompts" / "final_m3.txt"
    if not prompt_path.exists():
        raise FileNotFoundError("M3 evaluation prompt file not found.")

    prompt = prompt_path.read_text(encoding="utf-8")
    replacements = {
        "{question}": question,
        "{topic}": topic,
        "{difficulty}": difficulty,
        "{answer}": answer,
    }
    for placeholder, value in replacements.items():
        prompt = prompt.replace(placeholder, str(value))

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=model_name,
        contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )

    if not response.text:
        raise ValueError("Gemini returned an empty response.")

    evaluation = json.loads(response.text)

    score_categories = [
        "technical_accuracy",
        "completeness",
        "clarity",
        "practical_application",
    ]
    scores = evaluation.get("scores")
    if not isinstance(scores, dict):
        raise ValueError("Gemini response is missing the scores object.")

    total_score = 0
    for category in score_categories:
        details = scores.get(category)
        if not isinstance(details, dict):
            raise ValueError(f"Missing score details: {category}")
        score = details.get("score")
        if type(score) is not int or not 0 <= score <= 5:
            raise ValueError(f"Invalid score for {category}")
        if not isinstance(details.get("evidence"), str):
            raise ValueError(f"Missing evidence for {category}")
        total_score += score

    for field in ("summary", "strengths", "improvements", "missing_concepts", "follow_up_question"):
        if field not in evaluation:
            raise ValueError(f"Missing output field: {field}")

    for field in ("strengths", "improvements", "missing_concepts"):
        if not isinstance(evaluation[field], list) or not all(
            isinstance(item, str) for item in evaluation[field]
        ):
            raise ValueError(f"Invalid output field: {field}")

    evaluation["total_score"] = total_score
    return evaluation
