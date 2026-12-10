# iOS Reverse Engineering Agent

A small AI-assisted reverse-engineering tool I built to help analyse native iOS game binaries with Ghidra and Microsoft AI Foundry.

The project uses **GhidrAssistMCP** to connect Python with my local Ghidra instance and retrieve function information, pseudocode and assembly evidence. It then sends the selected evidence to a model deployed in Microsoft Foundry and displays the analysis in a Streamlit app.

The main goal is to make reverse engineering easier to investigate and explain. I use it to follow function calls, understand ARM64 instructions, inspect data flow and keep track of what is confirmed versus what is still an assumption.

> This is a development project, not an automated decompiler or a replacement for Ghidra. AI-generated conclusions need to be checked against the actual disassembly and other evidence.

## What it does

- Provides a Streamlit interface for starting and reviewing an investigation.
- Connects to Ghidra through GhidrAssistMCP using a local MCP connection.
- Retrieves selected function information and assembly evidence.
- Uses Microsoft Foundry Chat Completions to analyse the retrieved evidence.
- Retrieves optional callers, callees and local variables.
- Applies configurable limits to tool output and total evidence.
- Displays analysis reports, token usage and estimated request cost.

## Technologies Used

| Component | Technology |
|---|---|
| Interface | Streamlit |
| Language | Python |
| Reverse engineering | Ghidra |
| Ghidra integration | GhidrAssistMCP |
| MCP connection | Local SSE |
| AI model provider | Microsoft AI Foundry |
| Model API | Chat Completions |
| Model deployment | `gpt-6.2-sol` |

The application uses a local GhidrAssistMCP connection to retrieve evidence from Ghidra. It sends selected evidence to Microsoft Foundry for analysis. It does not use a saved Foundry Agent or the Responses API.

## Project Structure

```text
ios-reverse-engineering-agent/
│
├── app.py
├── foundry_agent.py
├── ghidra_mcp_client.py
│
├── requirements.txt
├── README.md
├── ARCHITECTURE.md
├── .env.example
└── .gitignore
```

## Requirements

- Windows, macOS or Linux.
- Python 3.14.3 (development environment).
- Ghidra with GhidrAssistMCP running locally.
- A Microsoft Foundry project and available model deployment.
- Azure authentication with access to the Foundry project.
- Python packages listed in `requirements.txt`.

## Setup on Windows

### 1. Clone the repository

```powershell
git clone https://github.com/Saral-09/ios-reverse-engineering-agent.git
cd ios-reverse-engineering-agent
```

### 2. Create and activate a virtual environment

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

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

Update the configuration with your own Foundry project endpoint, model deployment and GhidrAssistMCP endpoint.

Do not commit `.env` to GitHub.

### 5. Start Ghidra and GhidrAssistMCP

Open the target binary in Ghidra and make sure GhidrAssistMCP is running.

The local endpoint used during development is:

```text
http://127.0.0.1:8080/sse
```

### 6. Authenticate with Azure

```powershell
az login
```

Make sure your Azure account has permission to access the Foundry project.

### 7. Run the Streamlit app

```powershell
python -m streamlit run app.py
```

## Basic Workflow

1. Open the target binary in Ghidra.
2. Start GhidrAssistMCP.
3. Start the Streamlit application.
4. Enter the function name or address and investigation question.
5. Select which additional evidence to retrieve, such as callers, callees or local variables.
6. The Python application retrieves the evidence through GhidrAssistMCP and sends the selected information to Microsoft Foundry.
7. Review the analysis report and verify important findings in Ghidra.

## Limitations

- The quality of the report depends on the evidence successfully retrieved from Ghidra.
- Some functions may have incomplete pseudocode or missing information.
- The application may not retrieve every caller, callee or data reference automatically.
- Large functions can exceed model output limits.
- Static analysis does not confirm runtime behaviour or server-side logic.

## Security

Only analyse binaries and applications that you own or are authorised to inspect.

The target binary is analysed locally in Ghidra. However, selected function information, pseudocode and assembly evidence are sent to Microsoft Foundry for analysis.

Do not upload original game binaries, extracted application dumps, Ghidra databases, credentials or private analysis data to the public repository.

## Project Status

This is an actively developed prototype. I am continuing to improve evidence retrieval, report consistency and how the model explains reverse-engineering findings.
