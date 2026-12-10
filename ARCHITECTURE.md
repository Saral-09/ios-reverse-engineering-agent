# Architecture

This document explains how my iOS Reverse Engineering Agent works and how the different components communicate.

## Overview

The application uses Ghidra for binary analysis, GhidrAssistMCP to retrieve analysis evidence, Python to manage the workflow, Microsoft Foundry for AI analysis and Streamlit for the interface.

```text
              User
               |
               v
        Streamlit Interface
             app.py
               |
               v
    ReverseEngineeringAgent
               |
       +-------+-------+
       |               |
       v               v
GhidraMCPClient   Microsoft Foundry
       |          Chat Completions
       v               |
 GhidrAssistMCP        |
  Local MCP / SSE      |
       |               |
       v               |
     Ghidra            |
       |               |
       +-------+-------+
               |
               v
        Analysis Report
         in Streamlit
```

The target binary is opened and analysed locally in Ghidra. GhidrAssistMCP exposes Ghidra functionality through a local MCP connection, allowing Python to retrieve selected analysis evidence.

The retrieved evidence is then sent to Microsoft Foundry for interpretation.

## Main Components

### 1. Streamlit Interface

`app.py` provides the user interface.

It allows me to:

- Enter a function name or address.
- Specify the Ghidra program.
- Enter an investigation question.
- Select additional evidence such as callers, callees and local variables.
- Test the Ghidra and Foundry connections.
- View the generated report and token usage.
- Download the report as a Markdown file.

### 2. GhidrAssistMCP

GhidrAssistMCP connects my local Ghidra instance with the Python application through the Model Context Protocol (MCP).

The local connection uses the SSE endpoint:

```text
http://127.0.0.1:8080/sse
```

It allows the Python application to retrieve selected information from Ghidra, such as function details, pseudocode, disassembly and cross-references.

### 3. Python Orchestration

The Python application manages communication between GhidrAssistMCP and Microsoft Foundry.

Its responsibilities are to:

- Connect to the local Ghidra MCP server.
- Retrieve the requested function information.
- Collect optional callers, callees and local variables.
- Apply limits to the retrieved evidence.
- Prepare the model request.
- Send the selected evidence to Microsoft Foundry.
- Return the generated report and usage information to Streamlit.

### 4. Microsoft Foundry

Microsoft Foundry is used for AI-assisted analysis through the Chat Completions API.

The model receives the investigation question and selected Ghidra evidence. It then analyses the supplied information and generates a report explaining the function, instructions, calculations and relevant data flow.

Ghidra provides the actual binary evidence, while the model helps interpret and explain it.

## Analysis Workflow

1. Open the target binary in Ghidra.
2. Start GhidrAssistMCP.
3. Launch the Streamlit application.
4. Enter the target function and investigation question.
5. Python retrieves the requested evidence through GhidrAssistMCP.
6. The selected evidence is sent to Microsoft Foundry.
7. The model analyses the information and generates a report.
8. Streamlit displays the report, evidence logs and usage information.
9. Verify important findings against the original Ghidra analysis.

## Evidence and Request Limits

The application uses configurable limits to control how much Ghidra evidence is sent to the model.

This helps avoid unnecessarily large requests, excessive token usage and incomplete responses caused by output limits.

The application also displays token usage and estimated request cost when those details are available.

## Limitations

- The analysis depends on the information successfully retrieved from Ghidra.
- Some functions may have incomplete decompiler output.
- Large functions may need to be investigated in smaller parts.
- A static call path does not confirm actual runtime execution.
- AI-generated explanations need to be verified against the original assembly and other Ghidra evidence.

## Security

The target binary and Ghidra project remain in the local analysis environment.

However, the selected evidence retrieved through GhidrAssistMCP is sent to the configured Microsoft Foundry deployment.

Credentials, original application binaries, extracted game code and private Ghidra project files should not be included in the public GitHub repository.
