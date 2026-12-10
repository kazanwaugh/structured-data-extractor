from copy import deepcopy
from decimal import Decimal
from pathlib import Path

import pytest
from pydantic import ValidationError

from src.demo import FIXTURE, FixtureProvider
from src.extractor import SchemaExtractor, ingest_document
from src.schemas import InvoiceExtraction

SAMPLES = Path(__file__).resolve().parents[1] / "samples"


def test_golden_pdf_first_attempt(tmp_path):
    provider = FixtureProvider()
    text = ingest_document((SAMPLES / "invoice_messy.pdf").read_bytes(), "pdf")
    assert "INV-2047" in text and "$1,199.00" in text
    result = SchemaExtractor(provider, tmp_path).extract_with_retry(text)
    assert "INV-2047" in provider.prompts[0]
    assert result.execution_status == "SUCCESS"
    assert result.attempts_used == 1 and not result.error_log
    assert result.validated_data.total_amount == Decimal("1199.00")
    assert result.validated_data.invoice_date.isoformat() == "2024-10-12"


@pytest.mark.parametrize("field,value", [("quantity", 0), ("line_total", "-1.00"), ("quantity", "2")])
def test_line_constraints(field, value):
    invoice = deepcopy(FIXTURE)
    invoice["line_items"][0][field] = value
    with pytest.raises(ValidationError):
        InvoiceExtraction.model_validate(invoice)


def test_invoice_reconciliation():
    with pytest.raises(ValidationError, match="total_amount must match"):
        InvoiceExtraction.model_validate({**FIXTURE, "total_amount": "1199.03"})


def test_invoice_reconciliation_at_tolerance():
    InvoiceExtraction.model_validate({**FIXTURE, "total_amount": "1199.02"})


def test_html_ingestion_excludes_executable_markup():
    assert ingest_document("<script>discard()</script><p>Invoice</p>", "html") == "Invoice"
