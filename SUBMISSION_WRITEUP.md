# Submission Write-Up — EcoSaver Agent

## Problem Statement
Climate change and high utility rates make household energy and waste management crucial. However, households find it difficult to analyze utility billing rates, calculate their carbon footprints accurately, and locate recycling drop-off centers for specific waste categories. The EcoSaver Agent solves this by acting as a secure sustainability assistant that automates data gathering, calculations, and local facility mapping.

## Solution Architecture

```mermaid
graph TD
    START([START]) --> SecCheck[Security Checkpoint]
    SecCheck -- safe --> Orch[Orchestrator Agent]
    SecCheck -- unsafe --> FinalOut[Final Output]
    Orch -- delegates --> EA[Energy Analyst Agent]
    Orch -- delegates --> WS[Waste Specialist Agent]
    EA -- calls tools --> MCP[MCP Server]
    WS -- calls tools --> MCP
    Orch --> HITL[Human Review Node]
    HITL --> FinalOut
```

## Concepts Used

1. **ADK 2.0 Workflow API**: Implemented a directed acyclic graph in [app/agent.py](file:///c:/Users/aryaa/OneDrive/Desktop/ai%20agents%20first%20project/adk-workspace/ecosaver-agent/app/agent.py#L217-L226) with nodes and conditional edges.
2. **LlmAgents**:
   * `orchestrator`: Formulates unified plans.
   * `energy_analyst`: Evaluates utility consumption.
   * `waste_specialist`: Focuses on garbage, organic waste, and recycling.
3. **AgentTool**: Utilized inside [app/agent.py](file:///c:/Users/aryaa/OneDrive/Desktop/ai%20agents%20first%20project/adk-workspace/ecosaver-agent/app/agent.py#L90-L97) to allow the orchestrator to dynamically query specialized sub-agents.
4. **MCP Server**: Developed a Python MCP server in [app/mcp_server.py](file:///c:/Users/aryaa/OneDrive/Desktop/ai%20agents%20first%20project/adk-workspace/ecosaver-agent/app/mcp_server.py) to simulate external integrations.
5. **Security Checkpoint**: Implemented a custom workflow node at [app/agent.py](file:///c:/Users/aryaa/OneDrive/Desktop/ai%20agents%20first%20project/adk-workspace/ecosaver-agent/app/agent.py#L100-L188) protecting against injection, PII leak, and out-of-scope queries.
6. **Agents CLI**: Project scaffolded using `agents-cli scaffold create` and configured for local playground testing.

## Security Design

* **PII Scrubbing**: Searches for email addresses, phone numbers, and utility account numbers via regular expressions. This ensures that sensitive customer data is redacted before sending to LLM endpoints.
* **Prompt Injection Detection**: Scans user input for adversarial phrases (e.g. "ignore instructions"). If found, execution halts, logging a `CRITICAL` audit trail.
* **Structured Audit Logging**: Outputs JSON audit lines to [artifacts/security_audit.log](file:///c:/Users/aryaa/OneDrive/Desktop/ai%20agents%20first%20project/adk-workspace/ecosaver-agent/artifacts/security_audit.log) containing severity levels (`INFO`, `WARNING`, `CRITICAL`), events, and metadata.
* **Domain Relevance Filter**: Ensures queries are relevant to eco-conservation/waste, preventing generic abuse of the LLM quota.

## MCP Server Design

* `get_energy_rates`: Fetches estimated rates ($/kWh for electricity, $/therm for gas) based on the utility provider.
* `calculate_carbon_footprint`: Performs mathematical conversions to estimate CO2 emissions and matches them with tree absorption rates.
* `find_recycling_centers`: Maps waste types (compost, electronics, batteries) to local recycling facilities.

## Human-in-the-Loop (HITL) Flow

A `human_review` node intercepts the output of the orchestrator before printing. It yields a `RequestInput` with the proposed plan, pausing the workflow. The user must manually input `yes` or `approve` to finalize and output the plan. This represents a safety sign-off to ensure plan accuracy before saving it.

## Demo Walkthrough

1. **Household Energy Audit**: User requests carbon footprint analysis for PG&E utility usage. The orchestrator delegates to `energy_analyst` which calls `get_energy_rates` and `calculate_carbon_footprint`. The user reviews the plan and approves it.
2. **E-Waste Drop-off Search**: User searches for recycling centers for old laptop batteries. The orchestrator routes to `waste_specialist` which finds centers via `find_recycling_centers`.
3. **Security Interception**: User inputs a jailbreak prompt. The `security_checkpoint` blocks it immediately and records a critical security log.

## Impact & Value Statement

EcoSaver empowers individuals and businesses to make data-driven decisions about their resource footprint. By providing concrete rates, carbon metrics, and facility mapping in a secure, audited environment, it lowers the barrier to adopting sustainable household habits and reduces greenhouse gas emissions.
