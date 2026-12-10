"""Domain validation applied after decoding and after every repair."""
import re
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, model_validator

CENT_TOLERANCE = Decimal("0.02")
AMOUNT = re.compile(r"^[+-]?[$€£]?(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d{1,2})?$")


def normalize_money(value):
    if isinstance(value, bool) or not isinstance(value, (int, float, str, Decimal)):
        raise ValueError("Enter a number or a monetary string")
    text = str(value).strip()
    if not AMOUNT.fullmatch(text):
        raise ValueError("Use a finite amount with at most two decimal places")
    return Decimal(re.sub(r"[$€£,]", "", text))


def normalize_date(value):
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if not isinstance(value, str):
        raise ValueError("Use a date string")
    text = value.strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return date.fromisoformat(text)
    text = re.sub(r"(?<=\d)(?:st|nd|rd|th)\b|\s+of\b", "", text, flags=re.I)
    for pattern in ("%d %b, %Y", "%d %B, %Y", "%d %b %Y", "%d %B %Y"):
        try:
            return datetime.strptime(text, pattern).date()
        except ValueError:
            continue
    raise ValueError("Use YYYY-MM-DD or an unambiguous day-month-name date")


Money = Annotated[Decimal, Field(ge=0, le=Decimal("999999999.99")), BeforeValidator(normalize_money)]
UnitPrice = Annotated[Decimal, Field(gt=0, le=Decimal("999999999.99")), BeforeValidator(normalize_money)]
InvoiceDate = Annotated[date, BeforeValidator(normalize_date)]
Currency = Literal["USD", "EUR", "GBP"]


class StrictRecord(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", str_strip_whitespace=True)


class LineItem(StrictRecord):
    description: str = Field(min_length=1, max_length=300)
    quantity: int = Field(gt=0, le=1_000_000)
    unit_price: UnitPrice
    line_total: Money

    @model_validator(mode="after")
    def reconcile_line(self):
        if abs(self.quantity * self.unit_price - self.line_total) > CENT_TOLERANCE:
            raise ValueError("line_total must match quantity multiplied by unit_price")
        return self


class InvoiceExtraction(StrictRecord):
    invoice_number: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_/-]{0,39}$")
    vendor_name: str = Field(min_length=1, max_length=160)
    invoice_date: InvoiceDate
    line_items: list[LineItem] = Field(min_length=1, max_length=100)
    subtotal: Money
    tax_amount: Money
    total_amount: Money
    currency: Currency

    @model_validator(mode="after")
    def reconcile_invoice(self):
        line_sum = sum((item.line_total for item in self.line_items), Decimal("0"))
        if abs(line_sum - self.subtotal) > CENT_TOLERANCE:
            raise ValueError("subtotal must match the sum of line totals")
        if abs(line_sum + self.tax_amount - self.total_amount) > CENT_TOLERANCE:
            raise ValueError("total_amount must match summed line totals plus tax_amount")
        return self


class ExtractionResult(BaseModel):
    validated_data: InvoiceExtraction | None = None
    attempts_used: int
    error_log: list[str] = Field(default_factory=list)
    corrective_prompts: list[str] = Field(default_factory=list, repr=False)
    execution_status: Literal["SUCCESS", "REPAIRED_VIA_REFLECTION", "REPAIRED_VIA_HEURISTIC", "DLQ_FAILED"]
    dlq_id: str | None = None
