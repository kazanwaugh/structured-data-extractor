# Recording and submission

Keep your webcam overlay visible throughout. Use a synthetic invoice, keep secrets out of the frame, and aim for a recording of about six minutes.

| Time | What to show | What to say |
|---|---|---|
| 0:00–1:00 | Introduce yourself. Show the README diagram, folder layout, and `src/schemas.py`. | “I’m Kazan Waugh. I built the walkthrough around commercial invoices. The pipeline extracts source text, obtains structured data, and validates it before exposing it to downstream users. Decimal arithmetic and cross-field validation enforce reconciliation.” |
| 1:00–2:15 | Open `ai_prompt_log.md`, then point to `corrective_prompt` and `model_validate` in the code. | “The baseline resent the entire document on every retry and used a constructor that skipped validation after JSON repair. I bounded the retry context and applied the same validation gate to every repaired record.” |
| 2:15–3:40 | Show the running container, or your deployed app if using the cloud path. Extract the bundled PDF. Use the live provider for this pass if your key is configured. | “This source includes commas, currency symbols and a written date. The side-by-side view shows the original extracted text and its validated record. The badge confirms the invoice reconciles.” |
| 3:40–5:20 | Run the **reflect** scenario. Show the incorrect total, the corrective prompt and success on attempt two. Run **Simulate Edge Case Failure** and show the DLQ ID. | “These two failure paths use a scripted provider for repeatability. The first case returns an incorrect total and then corrects it. The second exhausts the retry budget and writes the failure for review.” |
| 5:20–6:00 | Run `uv run --locked pytest -v` and show the result. | “The suite covers PDF and HTML ingestion, constraint failures, reconciliation, reflection, heuristic repair and DLQ routing.” |

Confirm the video is 5:00–7:00, upload it to YouTube as Unlisted or Public, and check it plays from the link. Fill the actual links and deployment method before submitting.

```markdown
### Week 2 Hands-On Assignment Submission

* **Student Name:** Kazan Waugh
* **GitHub Repository URL:** [your repository URL]
* **Live Deployment URL (if applicable):** [actual URL or a note identifying the Docker demo shown in the video]
* **YouTube Video Link:** [unlisted or public link] (Duration: MM:SS)
* **Extraction Domain Implemented:** Commercial invoices
* **Validation Strategy:** Pydantic v2 + OpenAI Structured Outputs + Reflection Self-Correction
```
