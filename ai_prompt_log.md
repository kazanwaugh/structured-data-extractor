# Extraction Pipeline Audit

## Baseline generation prompt

Build a Python 3.11+ commercial invoice extraction pipeline from PDF text or HTML. Request a strict structured invoice, validate it with Pydantic v2, retry failures using exact validation messages, and repair syntactically broken JSON before sending irrecoverable records to a dead-letter queue. Keep the parsing, retry, and schema logic easy to test.

## Initial output

The baseline retry sketch generated for this project is in [docs/baseline.py.txt](docs/baseline.py.txt). It sent the original document back with each corrective request and used `model_construct` after trying a JSON repair. It was a sketch and was replaced before the app was run.

## Findings and corrections

| Finding in baseline | Consequence | Final change and evidence |
|---|---|---|
| Each retry put the full source and previous payload back into the request. | Large documents made every correction unnecessarily expensive and could crowd out the relevant errors. | `corrective_prompt` uses a 4,000-character source window plus a short omission marker, a 3,000-character output excerpt, and up to 12 field errors. The reflection test inspects the dispatched request. |
| The fallback used `model_construct` after JSON repair. | Syntactically valid JSON could become an accepted record even with missing fields or incorrect totals. | `model_validate` is mandatory after repair. Hard failures produce a DLQ entry and no validated data. Tests cover both valid repair and irrecoverable payloads. |
| Retry errors were flattened into a single string. | The correction request lost structured field paths and could include source values embedded in error output. | Corrections use `loc`, `msg`, and `type`, omitting the original input value. The reconciliation test exposes the exact total failure in the audit. |

The final code uses Pydantic v2 validators and `model_dump`. Decimal validation handles currency formatting and the 0.02 boundary. The date preprocessor accepts the sample’s written date and rejects ambiguous numeric layouts. The strict provider schema was checked through a mocked adapter call.
