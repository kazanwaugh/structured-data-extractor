# Resilient Unstructured Data Extraction

This project reads commercial invoices from PDFs with a text layer, HTML, or plain text. It requests a structured invoice from OpenAI, validates the result with Pydantic v2, and displays the reconciled record with an audit trail in Streamlit. The bundled documents are synthetic.

## Architecture

```mermaid
flowchart TD
    A["Invoice PDF, HTML, or text"] --> B["Extract document text"]
    B --> C["Strict JSON Schema request"]
    C --> D{"Pydantic validation"}
    D -->|Valid| E["Validated record and reconciliation"]
    D -->|Invalid and retries remain| F["Reflection with validation errors"]
    F --> C
    D -->|Retries exhausted or disabled| G["Heuristic JSON repair"]
    G --> H{"Revalidate repaired record"}
    H -->|Valid| E
    H -->|Invalid| I["Dead-letter queue"]
```

The provider schema constrains generation. Pydantic separately validates dates, money, quantities and cross-field arithmetic. Reflection sends the exact Pydantic error locations and messages, the previous output excerpt, and a bounded source excerpt. Three corrective retries after the initial call allow at most four provider calls. Retry delays are 0.25, 0.5, and 1 second. Heuristic JSON repair must pass the same validation gate.

## Run locally

Install [uv](https://docs.astral.sh/uv/) and use Python 3.11 or newer. The local environment was verified with Python 3.12.

```bash
uv sync --locked
uv run --locked python -m streamlit run src/app.py
uv run --locked pytest -v
```

For live extraction, copy `.env.example` to `.env` and set `OPENAI_API_KEY`. Keep this file private. `OPENAI_MODEL` defaults to `gpt-4o-mini`. Select **OpenAI Structured Outputs** in the app. **Offline fixture** runs with no key and uses scripted provider outputs for the two included samples. The hard-failure button always uses a scripted provider.

The live adapter uses strict JSON Schema in the OpenAI Chat Completions API. See the [API reference](https://developers.openai.com/api/reference/python/resources/chat/subresources/completions/methods/create).

## Run with Docker

```bash
docker compose up --build
```

Visit http://localhost:8501. The app uses a named volume for DLQ records. Add `.env` for live extraction. Test the container locally before using it as evidence for your video.

## Invoice data contract

| Field | Validation |
|---|---|
| `invoice_number` | Identifier pattern with letters, digits, underscores, slashes, or hyphens |
| `vendor_name` | Nonempty text |
| `invoice_date` | ISO date or unambiguous day and month name, normalized to ISO |
| `currency` | USD, EUR, or GBP |
| `line_items` | At least one item with description, positive integer quantity, positive unit price, and nonnegative line total |
| `subtotal`, `tax_amount`, `total_amount` | Decimal amounts, bounded and nonnegative, up to two fractional digits |

Each line total must equal quantity multiplied by unit price within 0.02. The subtotal must agree with the sum of line totals, and the grand total must agree with the line sum plus tax within 0.02. Common US-style thousands separators and currency symbols are normalized before strict validation. Decimal amounts serialize as strings to preserve precision.

## Demo and audit

1. Select **Sample PDF**, **Offline fixture**, and **success**. Confirm that the first attempt reconciles and displays JSON.
2. Set **Offline scenario** to **reflect** with reflection enabled. The first fixture returns an incorrect total. Open the audit to show the validation error and the exact corrective request. The second fixture is valid.
3. Click **Simulate Edge Case Failure**. Check the failed status, bounded attempts, and the DLQ record ID. Open the corresponding local JSON file if useful.
4. For an actual provider pass, select **OpenAI Structured Outputs** and extract one of the synthetic samples. Preview your screen recording so no secret appears.

The [audit log](ai_prompt_log.md) documents the draft and fixes for unbounded correction context and unvalidated heuristic fallback. The [recording walkthrough](docs/demo_and_submission.md) follows the assignment timing and has a submission template.

This app handles text-bearing PDFs. OCR must be performed before uploading an image-only scan. Reflection prompts and the local DLQ can contain invoice data or excerpts. Use synthetic data for demos, and restrict access and retention before handling real records. Local tests use fixture or mocked provider responses.
