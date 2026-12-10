from __future__ import annotations

import asyncio
from datetime import datetime

import streamlit as st
from dotenv import load_dotenv

from foundry_agent import ReverseEngineeringAgent
from ghidra_mcp_client import GhidraMCPClient

load_dotenv(override=True)
st.set_page_config(page_title="iOS Reverse Engineering Agent", page_icon="🔬", layout="wide")
st.title("iOS Reverse Engineering Agent")
st.caption("Local Ghidra evidence · Microsoft Foundry GPT-6.2 Sol · Chat Completions")

agent = None
agent_error = None
try:
    agent = ReverseEngineeringAgent()
except Exception as exc:
    agent_error = f"{type(exc).__name__}: {exc}"

with st.sidebar:
    st.subheader("Microsoft Foundry")
    st.write("**Model deployment:** `gpt-6.2-sol`")
    st.caption("Uses the direct Chat Completions API verified with your deployment. Does not call the saved Foundry Agent or Responses API.")
    if agent_error:
        st.error(agent_error)
    if st.button("Test Foundry Chat Completions", use_container_width=True, disabled=agent is None):
        try:
            with st.spinner("Sending a minimal request to GPT-6.2 Sol…"):
                result = agent.test_foundry_connection()
            st.success(result["reply"])
            st.caption(
                f"Model: {result['model']} · {result['input_tokens']} input · "
                f"{result['output_tokens']} output tokens · Request: {result['request_id']}"
            )
        except Exception as exc:
            st.error(f"Foundry test failed: {type(exc).__name__}: {exc}")

    st.divider()
    st.subheader("Ghidra connection")
    ghidra_endpoint = st.text_input(
        "GhidrAssistMCP endpoint",
        value=agent.ghidra.url if agent else "http://127.0.0.1:8080/sse",
    )
    if st.button("Test Ghidra connection", use_container_width=True):
        try:
            diagnostic = asyncio.run(GhidraMCPClient(ghidra_endpoint).diagnostics())
            st.success("Connected to GhidrAssistMCP.")
            st.write(f"Available tools: {diagnostic['tool_count']}")
            st.write(f"Read-only tools: {diagnostic['read_only_tool_count']}")
            if diagnostic.get("open_programs"):
                st.write("Open programs:")
                st.code(diagnostic["open_programs"])
        except Exception as exc:
            st.error(str(exc))

    st.divider()
    st.subheader("Evidence and cost limits")
    st.caption("Core evidence: function metadata, pseudocode and assembly. Optional callers/callees/variables are fetched locally before one model request.")
    st.caption("No agent preparation or cloud-side tool registration is required.")

st.markdown(
    "Enter a function name or address. The local app retrieves selected read-only evidence "
    "from Ghidra, then sends that evidence to GPT-6.2 Sol using the Chat Completions API. "
    "The saved Foundry Agent and Responses API are not used."
)

with st.form("analysis_form"):
    target = st.text_input("Function name or address", placeholder="e.g. FUN_100123456 or 0x02DD5528")
    program_name = st.text_input("Ghidra program name/path", placeholder="e.g. UnityFramework_SeaExplorer")
    question = st.text_area(
        "What should the model investigate?",
        value=(
            "Explain what this function does. Reconstruct the calculations and formulas. "
            "Explain parameters, return values, branches, relevant inputs and important callers/callees. "
            "Support conclusions with assembly addresses. Separate confirmed facts from assumptions."
        ),
        height=125,
    )
    col_a, col_b, col_c = st.columns(3)
    with col_a:
        include_callers = st.checkbox("Retrieve callers (max 8)", value=True)
    with col_b:
        include_callees = st.checkbox("Retrieve callees (max 10)", value=True)
    with col_c:
        include_variables = st.checkbox("Retrieve local variables", value=False)
    submitted = st.form_submit_button("Analyse function", type="primary", use_container_width=True)

if submitted:
    if agent is None:
        st.error("Foundry is not configured. Check FOUNDRY_PROJECT_ENDPOINT, FOUNDRY_MODEL_DEPLOYMENT and run az login.")
    else:
        try:
            with st.spinner("Retrieving evidence from local Ghidra, then analysing it with GPT-6.2 Sol…"):
                report, logs, usage = asyncio.run(
                    agent.analyse(
                        target, question, program_name,
                        include_callers=include_callers,
                        include_callees=include_callees,
                        include_variables=include_variables,
                    )
                )
            st.session_state["last_report"] = report
            st.session_state["last_logs"] = logs
            st.session_state["last_usage"] = usage
            st.session_state["last_target"] = target
            st.session_state["last_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        except Exception as exc:
            st.error(f"Analysis failed: {type(exc).__name__}: {exc}")

if st.session_state.get("last_report"):
    st.divider()
    st.subheader(f"Analysis report: {st.session_state.get('last_target', '')}")
    st.caption(f"Generated locally at {st.session_state.get('last_time', '')}")
    usage = st.session_state.get("last_usage", {})
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Input tokens", f"{usage.get('input_tokens', 0):,}")
    c2.metric("Output tokens", f"{usage.get('output_tokens', 0):,}")
    c3.metric("Cached input", f"{usage.get('cached_input_tokens', 0):,}")
    c4.metric("Estimated cost (USD)", f"${usage.get('estimated_cost_usd', 0.0):.5f}")
    st.caption(
        f"Model: {usage.get('model', 'unknown')} · API: {usage.get('api', 'unknown')} · "
        f"Ghidra calls: {usage.get('ghidra_calls', 0)} · Request ID: {usage.get('request_id', 'n/a')}"
    )
    report_tab, evidence_tab = st.tabs(["Analysis report", "Ghidra evidence and diagnostics"])
    with report_tab:
        st.markdown(st.session_state["last_report"])
        st.download_button(
            "Download Markdown report (optional)",
            data=st.session_state["last_report"].encode("utf-8"),
            file_name="analysis-report.md",
            mime="text/markdown",
        )
    with evidence_tab:
        for index, item in enumerate(st.session_state.get("last_logs", []), start=1):
            label = f"{index}. {item['tool']}" + (" · error" if item["error"] else " · success")
            with st.expander(label, expanded=False):
                st.json(item["input"])
                st.caption(f"{item.get('characters', 0):,} characters returned · truncated={item.get('truncated', False)}")
                st.code(item["output_preview"])

st.divider()
st.caption(
    "Read-only static analysis. The target binary is not executed or modified. "
    "Only selected Ghidra evidence is sent to Microsoft Foundry. Use only binaries "
    "you own or are authorised to analyse."
)
