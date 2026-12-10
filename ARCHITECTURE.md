# Architecture

This document explains how the current version of my reverse-engineering agent is put together.

The design is intentionally simple. Ghidra handles the binary analysis, Python manages the workflow, Microsoft Foundry provides the model, and Streamlit is the interface.

## Overview

```text
                User
                 |
                 v
          Streamlit interface
               app.py
                 |
                 v
       Python orchestration layer
       - Reads configuration
       - Manages the investigation
       - Requests Ghidra evidence
       - Limits the evidence size
       - Builds the model request
                 |
          +------+------+
          |             |
          v             v
   Local Ghidra MCP   Microsoft Foundry
       over SSE       Chat Completions
          |             |
          v             v
       Ghidra        GPT-6.2 Sol
          |             |
          +------+------+
                 |
                 v
        Analysis report in Streamlit
```

The target binary is opened and analysed locally in Ghidra. Python retrieves selected analysis results through the local MCP connection. The retrieved evidence is then sent to the configured Microsoft Foundry model for interpretation.

The whole binary is not intentionally uploaded as one model prompt. However, the function details, disassembly, pseudocode or other evidence selected by the application may be sent to Foundry. Do not use this workflow with material you are not authorised to share with the configured model service.

## Main components

### 1. Streamlit interface

`app.py` provides the user interface.

Its responsibilities are to:

- Accept the function address and investigation question.
- Start an analysis request.
- Display the resulting report.
- Show request information such as token usage or estimated cost when returned by the API.
- Surface errors from the Ghidra or Foundry stages.

Streamlit is the front end. It should not contain the reverse-engineering logic itself where that logic can be kept in a separate Python function or module.

### 2. Python orchestration

The Python layer connects the interface to the two external systems.

Its responsibilities are to:

- Load environment configuration.
- Connect to the local Ghidra MCP endpoint.
- Request the Ghidra information needed for the current investigation.
- Keep tool output within configured character limits.
- Build a focused prompt using the user's question and retrieved evidence.
- Send the request to Microsoft Foundry using Chat Completions.
- Return the model response and available usage information to Streamlit.

Keeping Ghidra retrieval under Python control makes it easier to limit the amount of evidence sent to the model. It also makes it possible to inspect which Ghidra results were actually retrieved instead of treating the model's description of a tool call as proof that the call succeeded.

### 3. Ghidra and the local MCP connection

Ghidra is responsible for loading and analysing the target binary.

The MCP extension exposes selected Ghidra operations to the Python application. The local endpoint used in the current setup is:

```text
http://127.0.0.1:8080/sse
```

Depending on the operations available in the running MCP extension, the application can request evidence such as:

- The open program and function information.
- Function metadata and address ranges.
- Disassembly and decompiler output.
- Callers, callees and cross-references.
- Relevant data references and memory information.

The agent should treat each returned result as evidence from Ghidra. If a function body was not retrieved, it must not describe that function's implementation based only on its name or on the caller's instructions.

### 4. Microsoft Foundry model

The current version uses a model deployment in Microsoft Foundry through the Chat Completions API.

The deployment name is configured through:

```dotenv
FOUNDRY_MODEL_DEPLOYMENT=gpt-6.2-sol
```

The project endpoint is configured through `FOUNDRY_PROJECT_ENDPOINT`.

The model receives a focused investigation prompt and the evidence collected by Python. It is responsible for explaining the assembly, identifying register and data flow relationships, and separating confirmed findings from interpretations and unknowns.

The model does not replace Ghidra. Ghidra supplies the binary evidence; the model helps interpret it.

### 5. Evidence limits and request cost

Large function bodies and long reports can exceed the model's output token limit. The application therefore has configuration values for limiting individual tool results and the total evidence included in a request.

```dotenv
FOUNDRY_MAX_OUTPUT_TOKENS=6000
GHIDRA_MAX_TOOL_OUTPUT_CHARS=6500
GHIDRA_MAX_TOTAL_EVIDENCE_CHARS=22000
```

These are starting values, not universal limits. They can be adjusted depending on the size of the function and the amount of detail needed.

The application may report token usage and an estimated request cost. Cost estimates depend on the configured rates and should be checked against the actual pricing for the Foundry deployment.

## Typical request flow

1. The user opens a target program in Ghidra and starts the local MCP server.
2. The user starts the Streamlit app and submits a function address with an investigation question.
3. Python connects to the configured Ghidra MCP endpoint.
4. Python retrieves the relevant function information and assembly evidence.
5. Python applies the configured output limits and prepares the request.
6. The application sends the prompt and selected evidence to the Foundry model using Chat Completions.
7. The model returns its analysis.
8. Streamlit displays the report and any available request usage information.
9. The user verifies important conclusions in Ghidra and can run a smaller follow-up investigation for missing evidence.

## Analysis principles

The project is designed around a few practical rules:

- **Address first:** Every important conclusion should point to the function or instruction that supports it.
- **Retrieve before concluding:** A function name or cross-reference is not a substitute for its body.
- **Separate facts from assumptions:** The report should identify what the instructions prove and what is only a likely interpretation.
- **Keep investigations focused:** Analyse one function or one clear relationship at a time when possible.
- **Verify in Ghidra:** The model's report is an aid to analysis, not ground truth.
- **Avoid unnecessary output:** Large reports cost more and can be harder to check.

## Error handling

A request can fail at different stages:

| Stage | Example issue | What to check |
| --- | --- | --- |
| Configuration | Missing endpoint or deployment | Check `.env` and variable names |
| Authentication | Foundry access denied | Check the signed-in Azure identity and project permissions |
| Ghidra MCP | Cannot connect to the local endpoint | Check that Ghidra and its MCP extension are running |
| Evidence retrieval | Function not found or no body returned | Check the active program, address space and function definition in Ghidra |
| Model request | API error | Check endpoint, deployment, permissions and service availability |
| Model response | `finish_reason=length` | Reduce the prompt/evidence or raise the output-token limit |
| Report generation | Empty or incomplete report | Preserve the raw API response and inspect the finish reason and output content |

An output-length error is not the same as a Ghidra analysis failure. It means the model response reached the configured output limit before a normal completion.

## Data and security boundaries

- The target binary and Ghidra project should remain in the user's authorised local analysis environment.
- Selected evidence retrieved by Python is sent to the configured Foundry deployment for analysis.
- Credentials belong in environment variables or the approved Azure credential store, not in source files.
- Local project databases, binaries, extracted application dumps and private reports should not be committed to the public repository.
- The tool should be used only with binaries and applications the user is authorised to inspect.

## Current limitations

- Function and cross-reference retrieval can be incomplete. A missing result should be reported as missing, not guessed.
- Some Ghidra functions have incomplete signatures or decompiler output. Register-level disassembly may be needed to understand them.
- Compiler-generated IL2CPP and async state-machine functions can be difficult to map back to their original managed methods.
- A static call path does not prove runtime execution order or server-side behaviour.
- The current workflow is a prototype. It does not guarantee a complete call graph or a correct interpretation of every function.
