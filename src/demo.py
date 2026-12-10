"""Deterministic provider responses for screenshots, video, and repeatable QA."""
import json

FIXTURE = {
    "invoice_number": "INV-2047", "vendor_name": "Northline Office Supply",
    "invoice_date": "12th of Oct, 2024",
    "line_items": [
        {"description": "Monitor stand", "quantity": 2, "unit_price": "$45.00", "line_total": "90.00"},
        {"description": "Conference display", "quantity": 1, "unit_price": "$1,000.00", "line_total": "1000.00"},
    ],
    "subtotal": "1090.00", "tax_amount": "109.00", "total_amount": "$1,199.00", "currency": "USD",
}


class FixtureProvider:
    def __init__(self, scenario: str = "success"):
        self.scenario = scenario
        self.prompts = []

    def generate(self, prompt: str) -> str:
        self.prompts.append(prompt)
        if self.scenario == "hard":
            return "irrecoverable fixture"
        response = FIXTURE.copy()
        if self.scenario == "reflect" and len(self.prompts) == 1:
            response["total_amount"] = "1234.00"
        output = json.dumps(response)
        if self.scenario == "heuristic":
            return output[:-1] + ",}"
        return output
