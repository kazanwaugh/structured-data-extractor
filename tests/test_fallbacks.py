import json
from types import SimpleNamespace

from src.demo import FixtureProvider
from src.extractor import OpenAIInvoiceProvider, SchemaExtractor


def test_reflection_can_repair_on_attempt_two(tmp_path):
    provider = FixtureProvider("reflect")
    pauses = []
    result = SchemaExtractor(provider, tmp_path, pauses.append).extract_with_retry("Invoice INV-2047")
    assert result.execution_status == "REPAIRED_VIA_REFLECTION"
    assert result.attempts_used == 2 and pauses == [0.25]
    assert result.corrective_prompts == provider.prompts[1:]
    assert "total_amount must match" in result.corrective_prompts[0]


def test_dlq_after_three_corrective_requests(tmp_path):
    provider = FixtureProvider("hard")
    engine = SchemaExtractor(provider, tmp_path, lambda _: None)
    result = engine.extract_with_retry("Irrecoverable invoice", max_retries=3)
    assert result.execution_status == "DLQ_FAILED" and result.validated_data is None
    assert result.attempts_used == 4 and len(result.corrective_prompts) == 3
    path = tmp_path / f"{result.dlq_id}.json"
    assert json.loads(path.read_text())["last_payload"] == "irrecoverable fixture"


def test_heuristic_repair_without_reflection(tmp_path):
    engine = SchemaExtractor(FixtureProvider("heuristic"), tmp_path)
    result = engine.extract_with_retry("Invoice INV-2047", reflect=False)
    assert result.execution_status == "REPAIRED_VIA_HEURISTIC"
    assert result.attempts_used == 1 and not result.corrective_prompts


def test_openai_adapter_requests_strict_json_schema():
    adapter = OpenAIInvoiceProvider.__new__(OpenAIInvoiceProvider)
    adapter.model = "fixture-model"
    requests = []

    def fake_create(**kwargs):
        requests.append(kwargs)
        message = SimpleNamespace(refusal=None, content="{}")
        return SimpleNamespace(choices=[SimpleNamespace(message=message, finish_reason="stop")])

    adapter.client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=fake_create)))
    assert adapter.generate("Extract this invoice") == "{}"
    response_format = requests[0]["response_format"]
    assert response_format["type"] == "json_schema"
    assert response_format["json_schema"]["strict"] is True
