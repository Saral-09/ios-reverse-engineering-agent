# Architecture – iOS Reverse Engineering Agent

## 1. System Design

The application is built around three main parts:

- **Ghidra:** Analyses the target binary and provides reverse-engineering evidence.
- **Python:** Connects the different components, retrieves evidence and manages the analysis request.
- **Microsoft Foundry:** Processes the retrieved evidence and generates the analysis report.

Streamlit is used as the interface to interact with the application.

## 2. Component Architecture

```mermaid
flowchart TD
    USER[User]
    UI[Streamlit - app.py]

    subgraph LOCAL["Local Analysis Environment"]
        GA[ReverseEngineeringAgent]
        GC[GhidraMCPClient]
        MCP[GhidrAssistMCP]
        GH[Ghidra]
    end

    subgraph CLOUD["Microsoft Foundry"]
        API[Chat Completions API]
        MODEL[GPT-6.2 Sol]
    end

    USER --> UI
    UI --> GA
    GA --> GC
    GC --> MCP
    MCP --> GH
    GH --> MCP
    MCP --> GC
    GC --> GA
    GA --> API
    API --> MODEL
    MODEL --> GA
    GA --> UI
    UI --> USER
```

The local analysis components handle Ghidra communication and evidence retrieval. Microsoft Foundry handles the AI analysis using the selected evidence.

## 3. Application Components

### 3.1 Streamlit – `app.py`

This is the main entry point of the application.

It handles the user interface and passes the investigation details to the backend.

It is responsible for:

- Receiving the target function name or address.
- Taking the Ghidra program name or path.
- Accepting the investigation question.
- Selecting additional evidence to retrieve.
- Testing the Foundry and Ghidra connections.
- Displaying the analysis report and request information.
- Providing an option to download the report as Markdown.

The main analysis request is passed to `ReverseEngineeringAgent` through its `analyse()` method.

### 3.2 Reverse Engineering Agent – `foundry_agent.py`

This component manages the main analysis process.

It coordinates the evidence retrieval and communication with Microsoft Foundry.

Its responsibilities include:

- Preparing the investigation request.
- Retrieving the required Ghidra evidence.
- Collecting optional callers, callees and local variables.
- Applying evidence and output limits.
- Preparing the prompt for the model.
- Sending the request through Chat Completions.
- Processing the model response.
- Returning the report, logs and usage information.

It also handles the Foundry connection test used by the Streamlit interface.

### 3.3 Ghidra MCP Client – `ghidra_mcp_client.py`

This component handles communication with the local GhidrAssistMCP server.

It is used to retrieve reverse-engineering information from Ghidra.

The application can request information such as:

- Function details and addresses.
- Decompiled pseudocode.
- Assembly instructions.
- Function callers and callees.
- Local variables and other relevant information.

The retrieved information is used as evidence for the model's analysis.

### 3.4 GhidrAssistMCP and Ghidra

GhidrAssistMCP provides the connection between the Python application and Ghidra through the local MCP server.

Ghidra remains responsible for the actual binary analysis, including disassembly and decompilation.

The MCP connection allows the application to request selected information without manually copying every function's contents from Ghidra.

The local endpoint used during development is:

```text
http://127.0.0.1:8080/sse
```

### 3.5 Microsoft Foundry

Microsoft Foundry provides the model used to interpret the retrieved Ghidra evidence.

The application currently uses GPT-6.2 Sol through the Chat Completions API.

The model receives the investigation question and selected evidence from the Python application. It then generates an explanation of the function, instructions, calculations and relevant data flow.

## 4. Analysis Data Flow

The analysis process follows this sequence:

**Step 1 – User Input**

The user enters a function name or address, Ghidra program information and an investigation question through Streamlit.

**Step 2 – Evidence Retrieval**

The Python application requests the required information from Ghidra through GhidrAssistMCP.

**Step 3 – Additional Evidence**

Depending on the selected options, the application also retrieves callers, callees and local variables.

**Step 4 – Evidence Preparation**

The retrieved information is prepared for the model request. Character limits are applied to avoid sending unnecessarily large amounts of data.

**Step 5 – AI Analysis**

The selected evidence and investigation question are sent to GPT-6.2 Sol through Microsoft Foundry Chat Completions.

**Step 6 – Report Generation**

The model returns its analysis, which is processed by the Python application.

**Step 7 – Results Display**

Streamlit displays the generated report, Ghidra retrieval logs and available token usage and estimated cost information.

## 5. Evidence Handling

One important part of this project is controlling how much Ghidra information is sent to the model.

Large functions can produce lengthy pseudocode and assembly output. Sending too much information in one request can increase token usage or cause the response to reach its output limit.

To manage this, the application uses configurable limits for:

- Individual Ghidra tool output.
- Total evidence included in a request.
- Maximum model response tokens.

The application also keeps retrieval information and diagnostics so the user can review which evidence was collected.

## 6. Request and Error Handling

Different parts of the application can fail independently.

| Component | Possible issue |
|---|---|
| Streamlit | Invalid input or application error |
| Ghidra MCP | Local server unavailable |
| Evidence retrieval | Function not found or incomplete output |
| Microsoft Foundry | Authentication or API request failure |
| Model response | Incomplete response due to output limits |
| Report generation | Missing or incomplete analysis |

Connection testing is available through the Streamlit sidebar for both Microsoft Foundry and GhidrAssistMCP.

## 7. Local and Cloud Processing

The target binary is opened and analysed locally through Ghidra.

GhidrAssistMCP provides access to selected analysis information, which is retrieved by the Python application.

Only the selected evidence required for the investigation is sent to Microsoft Foundry. The entire binary is not intentionally uploaded as part of the model request.

This separation allows the application to use local reverse-engineering tools while using a cloud-hosted model to help interpret the results.

## 8. Design Considerations

The application follows a few important principles:

- **Evidence-based analysis:** Important conclusions should be supported by actual Ghidra output.
- **Focused requests:** Retrieve only the information needed for the current investigation.
- **Controlled input size:** Apply evidence limits to manage token usage and request size.
- **Verification:** AI-generated conclusions should be checked against the original Ghidra analysis.
- **Separation of components:** Keep the user interface, Ghidra communication and Foundry integration in separate Python modules where possible.

The model is used to assist with understanding the binary, not to replace Ghidra or confirm runtime behaviour.
