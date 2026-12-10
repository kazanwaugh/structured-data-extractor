import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from src.demo import FixtureProvider
from src.extractor import OpenAIInvoiceProvider, SchemaExtractor, ingest_document

load_dotenv()
SAMPLES = Path(__file__).resolve().parents[1] / "samples"
st.set_page_config(page_title="Invoice extraction", layout="wide")
st.title("Invoice extraction")
st.caption("Commercial invoice extraction, reconciliation, and validation audit")
mode = st.radio("Provider", ["Offline fixture", "OpenAI Structured Outputs"], horizontal=True)
if mode == "Offline fixture":
    st.info("Offline mode uses a scripted provider for the bundled synthetic invoices.")
source_type = st.radio(
    "Document source", ["Sample PDF", "Sample HTML", "Upload PDF", "Paste HTML", "Paste text"],
    horizontal=True,
)
upload = st.file_uploader("Invoice PDF", type=["pdf"]) if source_type == "Upload PDF" else None
pasted = st.text_area("Invoice input", height=220) if source_type.startswith("Paste") else ""
reflect = st.toggle("Enable reflection self-correction", value=True)
scenario = st.selectbox("Offline scenario", ["success", "reflect"], disabled=mode != "Offline fixture")
run, failure = st.columns(2)
extract = run.button("Extract invoice", type="primary")
hard_failure = failure.button("Simulate Edge Case Failure")

if extract or hard_failure:
    st.session_state.pop("invoice_run", None)
    try:
        if source_type == "Sample PDF":
            source = ingest_document((SAMPLES / "invoice_messy.pdf").read_bytes(), "pdf")
        elif source_type == "Sample HTML":
            source = ingest_document((SAMPLES / "vendor_contract.html").read_text(), "html")
        elif source_type == "Upload PDF":
            if upload is None:
                raise ValueError("Choose a PDF before extracting.")
            source = ingest_document(upload.getvalue(), "pdf")
        else:
            source = ingest_document(pasted, "html" if source_type == "Paste HTML" else "text")

        if hard_failure:
            provider = FixtureProvider("hard")
            executed_mode = "Scripted hard failure"
        elif mode == "Offline fixture":
            if source_type not in {"Sample PDF", "Sample HTML"}:
                raise ValueError("Choose a bundled sample for the offline fixture, or switch to OpenAI.")
            provider = FixtureProvider(scenario)
            executed_mode = f"Offline fixture · {scenario}"
        else:
            api_key = os.environ.get("OPENAI_API_KEY")
            if not api_key:
                raise ValueError("Set OPENAI_API_KEY before running live extraction.")
            provider = OpenAIInvoiceProvider(api_key, os.environ.get("OPENAI_MODEL", "gpt-4o-mini"))
            executed_mode = mode
        with st.spinner("Extracting and validating the invoice…"):
            result = SchemaExtractor(provider, Path(os.environ.get("DLQ_DIR", "dlq"))).extract_with_retry(
                source, reflect=reflect
            )
        st.session_state.invoice_run = (source, result, executed_mode)
    except ValueError as exc:
        st.error(str(exc))

if "invoice_run" in st.session_state:
    source, result, executed_mode = st.session_state.invoice_run
    st.caption(executed_mode)
    raw, validated = st.columns(2)
    raw.subheader("Source text")
    raw.code(source, language=None)
    validated.subheader("Validated record")
    if result.validated_data is None:
        validated.error("Reconciliation unavailable. No record was accepted.")
    else:
        validated.success("Reconciled · line amounts and invoice totals agree")
        validated.json(result.validated_data.model_dump(mode="json"))
    st.write(f"**{result.execution_status}** · {result.attempts_used} provider attempt(s)")
    if result.dlq_id:
        st.write(f"Dead-letter record · `{result.dlq_id}.json`")
    with st.expander("Validation and reflection audit", expanded=bool(result.error_log)):
        for message in result.error_log:
            st.text(message)
        for number, prompt in enumerate(result.corrective_prompts, start=1):
            st.markdown(f"**Corrective request {number}**")
            st.code(prompt, language="json")
        if not result.error_log:
            st.write("Passed validation on the first attempt.")
