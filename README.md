# iOS Reverse Engineering Agent

A small AI-assisted reverse-engineering tool I built to help analyse native iOS game binaries with Ghidra and Microsoft AI Foundry.

The project uses a local Ghidra MCP connection to retrieve function information and assembly evidence. It then sends the selected evidence to a model deployed in Microsoft Foundry and displays the analysis in a Streamlit app.

The main goal is to make reverse engineering easier to investigate and explain. I use it to follow function calls, understand ARM64 instructions, inspect data flow and keep track of what is confirmed versus what is still an assumption.

> This is a development project, not an automated decompiler or a replacement for Ghidra. AI-generated conclusions need to be checked against the actual disassembly and other evidence.

## What it does

- Provides a Streamlit interface for starting and reviewing an investigation.
- Connects to a locally running Ghidra MCP server.
- Retrieves selected Ghidra evidence for the target program and functions.
- Uses a Microsoft Foundry model through Chat Completions to analyse the retrieved evidence.
- Produces reports with function addresses, instruction references, register usage, data flow and unresolved questions.
- Applies configurable limits to tool output and total evidence so requests do not become unnecessarily large.
- Displays model usage and estimated request cost when those details are available.

## Current setup

This is the setup I have used during development:

| Component | Current setup |
| --- | --- |
| Interface | Streamlit |
| Language | Python |
| Reverse-engineering tool | Ghidra |
| Ghidra connection | Local Ghidra MCP over SSE |
| Model provider | Microsoft AI Foundry |
| Model API | Chat Completions |
| Model deployment | `gpt-6.2-sol` |
| Local Ghidra endpoint | `http://127.0.0.1:8080/sse` |

The application uses the Foundry project endpoint and deployment configured in the local environment. It does not require a separate hosted agent for the current Chat Completions workflow.

## Project layout

The repository should stay small and only contain the code and documentation needed to run the tool.

```text
ios-re-agent/
├── app.py
├── requirements.txt
├── README.md
├── ARCHITECTURE.md
├── .env.example
├── .gitignore
├── prompts/
│   └── analysis_prompt.md          # Optional: reusable analysis instructions
└── tests/
    └── test_foundry_connection.py  # Optional: sanitised connection test
```

Only create the `prompts/` and `tests/` folders if you are actually keeping reusable prompts or tests in the repository. If the current project has more Python modules, keep them and reflect the real layout here.

## Requirements

- Windows, macOS or Linux.
- Python. My current development environment uses Python 3.14.3.
- Ghidra with the Ghidra MCP extension running locally.
- A Microsoft Foundry project and an available model deployment.
- The Python packages listed in `requirements.txt`.
- Azure authentication configured for the identity method used by the application.

The versions I confirmed in my local virtual environment during development were:

- `azure-ai-projects==2.11.0`
- `openai==3.54.0`

Keep `requirements.txt` as the source of truth for the versions required by the code you are publishing.

## Setup on Windows

### 1. Clone the repository

```powershell
git clone <your-repository-url>
cd ios-re-agent
```

### 2. Create and activate a virtual environment

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If Python 3.14 is not installed, use a Python version supported by the dependencies in `requirements.txt`.

### 3. Install dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Copy `.env.example` to `.env`:

```powershell
Copy-Item .env.example .env
```

Then update `.env` with your own Foundry project endpoint, deployment name and local Ghidra MCP address.

Do not commit `.env`. It is ignored by Git because local configuration and credentials should stay out of the repository.

If the application uses Azure `DefaultAzureCredential`, sign in with an identity that has access to the Foundry project before starting the app. For example, you can use the Azure CLI login flow if it is configured for your environment.

### 5. Start Ghidra and its MCP server

Open the authorised target program in Ghidra and make sure the MCP extension is running. The default local endpoint used during my development is:

```text
http://127.0.0.1:8080/sse
```

Change `GHIDRA_MCP_URL` in `.env` if your local setup uses a different address.

### 6. Run the Streamlit app

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

## Basic workflow

1. Open the target binary in Ghidra.
2. Start the Ghidra MCP server.
3. Start the Streamlit application.
4. Enter the function or investigation details in the app.
5. Let the Python layer retrieve the relevant Ghidra evidence.
6. Review the model's report and verify important findings in Ghidra.

For reliable results, start with one function and a focused question. Ask for the exact instructions, register values, field offsets and call sites that support the conclusion. If a helper function is important, retrieve that function's body separately instead of assuming its behaviour from the caller.

## Configuration

The `.env.example` file contains the configuration names used by the current project setup:

| Variable | Purpose |
| --- | --- |
| `FOUNDRY_PROJECT_ENDPOINT` | Microsoft Foundry project endpoint |
| `FOUNDRY_MODEL_DEPLOYMENT` | Model deployment name |
| `GHIDRA_MCP_URL` | Local Ghidra MCP SSE endpoint |
| `FOUNDRY_MAX_OUTPUT_TOKENS` | Maximum response length requested from the model |
| `GHIDRA_MAX_TOOL_OUTPUT_CHARS` | Limit for an individual Ghidra tool result |
| `GHIDRA_MAX_TOTAL_EVIDENCE_CHARS` | Limit for the evidence sent into an analysis request |

The token and evidence limits are there to manage response length and API usage. Increasing them can help with larger functions, but it can also increase cost and make reports harder to review. A `finish_reason=length` response means the model hit its output limit; use a more focused prompt or increase the configured output limit when needed.

Any cost-per-token values used by the application are estimates. Check the pricing for your own Foundry deployment rather than treating an estimate in a report as an invoice.

## Limitations

- The quality of the report depends on the Ghidra evidence that was successfully retrieved.
- A caller reference does not prove what a callee does. Retrieve the callee body before assigning it behaviour.
- A decompiler result can be incomplete or unavailable. ARM64 disassembly should be used to verify important conclusions.
- Decompiled names and field names from a dump are useful clues, but they should be matched to the correct binary and build.
- The application may not retrieve every caller, callee, reference or data structure automatically.
- Large functions can exceed model output limits. Break the investigation into smaller tasks.
- The tool does not establish runtime behaviour unless that is separately tested.

## Security and repository hygiene

Only analyse binaries and applications that you own or are authorised to inspect.

Before pushing to GitHub, check that the repository does **not** contain:

- `.env`, API keys, tokens, passwords or private certificates.
- `.venv/`, Python caches or local log files.
- Original application binaries, decrypted executables or proprietary game assets.
- Ghidra project databases, imported binaries or temporary analysis files.
- Extracted metadata dumps such as `dump.cs` unless you own the contents and have a clear reason to publish them.
- Personal analysis reports that contain private data, account identifiers or unpublished findings.

The GitHub repository should contain the agent code and reusable documentation, not the target application or its private data.

## Project status

This is an actively developed prototype. The current working path is Streamlit + local Ghidra MCP + Microsoft Foundry Chat Completions. I am improving evidence retrieval, report consistency and error handling as I use it on real reverse-engineering tasks.
