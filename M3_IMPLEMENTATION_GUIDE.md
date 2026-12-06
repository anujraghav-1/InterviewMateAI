# InterviewMate AI — M3 update

## What changed

1. `backend/prompts/baseline_m1.txt` stores the M1 baseline prompt for comparison.
2. `backend/prompts/final_m3.txt` is the M3 final prompt. It retains the M2 fairness refinements and adds:
   - stricter evidence discipline (do not claim the candidate said something they did not say);
   - explicit separation of stated evidence from inference;
   - SQL/DBMS dialect qualification when behavior is database-specific;
   - stricter output-field and JSON-type instructions.
3. `backend/services/evaluation_service.py` now loads `final_m3.txt` and validates the expected output fields and evidence.
4. `backend/benchmark/test_cases.json` contains 10 newly prepared M3 cases, including two hard cases.
5. `backend/benchmark/run_benchmark.py` runs every case through both M1 and M3 prompts using the same model and saves the raw structured outputs under `backend/benchmark/results/`.

The existing `backend/prompts/evaluation_v1.txt` is retained as the M2 prompt record. The frontend and question-generation flow are unchanged.

## Important benchmark notes

- These are new M3 benchmark cases, not recovered M2 test answers.
- Both prompts receive exactly the same question, topic, difficulty, and candidate answer for each case.
- The script records model outputs. It does not assign or fabricate quality scores.
- After the run, review each pair of outputs using the same human scoring rubric (for example: technical accuracy, completeness/fairness, and format compliance).
- Use the actual observed results and calculate averages only after scoring. Do not report the M2 average of 15.06/20 as an M1 baseline score; it is the aggregate from the 18-case M2 experiment recorded in `Benchmark Log/log.txt`.

## Setup

1. Keep your existing `.env` in the project root. It should contain:
   `GEMINI_API_KEY=your_actual_key`
   `GEMINI_MODEL=gemini-3.5-flash-lite`
2. Do not upload or commit `.env`.
3. Ensure dependencies are installed from the project root:
   `pip install -r requirements.txt`
4. Run the benchmark from the project root:
   `python -m backend.benchmark.run_benchmark`
5. Find the generated JSON file in:
   `backend/benchmark/results/`

## Test the application

From the project root, start the backend using your existing method, for example:
`uvicorn backend.main:app --reload`

In another terminal:
`cd frontend`
`npm install` (only if dependencies are not installed)
`npm run dev`

Then test:
- `/health` returns `{"status":"healthy"}`.
- Start an interview and answer a question.
- Confirm the evaluation displays four criterion scores, evidence, feedback, and a total out of 20.
- Complete all five questions and confirm the final summary still works.

Also run:
`cd frontend && npm run build`
and
`cd frontend && npm run lint`

## Before submitting M3

- Complete the baseline-vs-final human review using the generated results.
- Include approximately 10 paired cases, 2+ difficult/unusual cases, the actual criterion scores, and averages in the report.
- Include the complete M1 and M3 prompts in the report prompt sheet, in execution order.
- Describe the V4 additions as changes made for M3. Do not claim they improved measured performance until the paired results support that conclusion.
