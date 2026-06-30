import datetime
import json
import os
import re
from google.adk.agents import Agent
from google.adk.tools import AgentTool
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters
from google.adk.workflow import Workflow, node, START
from google.adk.agents.context import Context
from google.adk.events.event import Event
from google.adk.events.request_input import RequestInput
from google.adk.apps import App, ResumabilityConfig
from google.genai import types
from .config import config

# Set up logging directory
log_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "artifacts"))
os.makedirs(log_dir, exist_ok=True)
log_file_path = os.path.join(log_dir, "security_audit.log")

def log_security_event(severity: str, event_type: str, details: dict):
    log_entry = {
        "timestamp": datetime.datetime.utcnow().isoformat() + "Z",
        "severity": severity,
        "event_type": event_type,
        "details": details
    }
    with open(log_file_path, "a") as f:
        f.write(json.dumps(log_entry) + "\n")
    print(f"SECURITY AUDIT [{severity}]: {event_type} - {json.dumps(details)}")

# 1. MCP Server Configuration
# Stdio parameters for spawning the local MCP server process
mcp_script_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "mcp_server.py"))

mcp_toolset = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command="uv",
            args=["run", mcp_script_path]
        )
    )
)

# 2. Sub-Agents Definition
energy_analyst = Agent(
    name="energy_analyst",
    model=config.model,
    instruction="""You are an expert Home Energy Analyst.
Your goal is to evaluate household energy consumption (electricity, natural gas, solar) and recommend savings plans.
You have access to MCP tools to get energy rates and calculate carbon footprint.
Always use get_energy_rates and calculate_carbon_footprint to back up your recommendations with data.
Suggest specific actionable ways to reduce energy costs and environmental impact.""",
    description="Analyzes electricity, gas usage, utility bills, solar potential, and carbon footprint.",
    tools=[mcp_toolset]
)

waste_specialist = Agent(
    name="waste_specialist",
    model=config.model,
    instruction="""You are a Waste & Recycling Specialist.
Your goal is to help users manage household waste, compost, recycling, and packaging.
You can find recycling centers or drop-off locations for specific waste types (like electronics, batteries, compost) using the find_recycling_centers tool.
Provide recommendations on reducing waste, setting up composting, and recycling correctly.""",
    description="Analyzes garbage, recycling, food waste, composting, packaging, and recycling center locations.",
    tools=[mcp_toolset]
)

# 3. Orchestrator definition
orchestrator = Agent(
    name="orchestrator",
    model=config.model,
    instruction="""You are the EcoSaver Orchestrator.
Your job is to coordinate and formulate a comprehensive household sustainability recommendation.
When a user asks a question:
1. If it's about energy usage, utility rates, or carbon footprint, delegate to the energy_analyst.
2. If it's about garbage, recycling, composting, or finding recycling centers, delegate to the waste_specialist.
3. If it covers both or general sustainability, call both agents as needed.
Combine their reports into a clean, well-formatted, and structured EcoSaver Plan with bulleted steps.
Be concise and focus on actionable advice.""",
    sub_agents=[energy_analyst, waste_specialist],
    tools=[AgentTool(energy_analyst), AgentTool(waste_specialist)]
)

# 4. Security Checkpoint Node
@node
def security_checkpoint(ctx: Context, node_input: types.Content) -> Event:
    # Extract text from Content
    text = ""
    if hasattr(node_input, "parts") and node_input.parts:
        text = "".join(part.text for part in node_input.parts if part.text)
    else:
        text = str(node_input)
    
    original_text = text
    
    # Prompt Injection Check
    injection_keywords = [
        "ignore previous instructions", "bypass safety", "system prompt",
        "override rules", "you are now a", "jailbreak", "ignore instructions"
    ]
    injection_detected = False
    matched_keyword = None
    for kw in injection_keywords:
        if kw in text.lower():
            injection_detected = True
            matched_keyword = kw
            break
            
    if injection_detected:
        log_security_event(
            severity="CRITICAL",
            event_type="PROMPT_INJECTION_DETECTED",
            details={"matched_keyword": matched_keyword, "input_length": len(original_text)}
        )
        return Event(
            output="Security check failed: Prompt injection keyword detected.",
            route="unsafe"
        )
        
    # PII Scrubbing (Email, Phone, Utility Account Number)
    pii_patterns = {
        "email": r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+',
        "phone": r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b',
        "utility_account": r'\b\d{4,6}[- ]?\d{4,6}[- ]?\d{1,4}\b'
    }
    
    scrubbed_text = text
    scrubbed_details = {}
    for pii_type, pattern in pii_patterns.items():
        matches = re.findall(pattern, text)
        if matches:
            scrubbed_details[pii_type] = len(matches)
            scrubbed_text = re.sub(pattern, f"[{pii_type.upper()}_REDACTED]", scrubbed_text)
            
    if scrubbed_details:
        log_security_event(
            severity="WARNING",
            event_type="PII_REDACTED",
            details={"redacted_types": scrubbed_details, "original_length": len(original_text)}
        )
    
    # Domain relevance check
    eco_keywords = [
        "energy", "electricity", "gas", "solar", "power", "bill", "rate", 
        "carbon", "emission", "waste", "recycle", "garbage", "trash", 
        "compost", "landfill", "sustainability", "eco", "green", "appliances",
        "lighting", "insulation", "heating", "cooling", "water", "coned", "pg&e", "pge"
    ]
    is_relevant = any(kw in scrubbed_text.lower() for kw in eco_keywords)
    
    greetings = ["hello", "hi", "hey", "help", "who are you", "what can you do"]
    is_greeting = any(g in scrubbed_text.lower().split() for g in greetings)
    
    if not is_relevant and not is_greeting:
        log_security_event(
            severity="WARNING",
            event_type="OUT_OF_SCOPE_QUERY",
            details={"query": scrubbed_text[:100]}
        )
        return Event(
            output="I can only assist with household sustainability, energy rates, carbon footprints, and waste management queries.",
            route="unsafe"
        )
        
    log_security_event(
        severity="INFO",
        event_type="SECURITY_PASSED",
        details={"pii_redacted": bool(scrubbed_details), "query_preview": scrubbed_text[:50]}
    )
    
    # Store scrubbed query in state for orchestrator
    ctx.state["scrubbed_query"] = scrubbed_text
    
    return Event(
        output=scrubbed_text,
        route="safe"
    )

# 5. Human Review Node (HITL)
@node(rerun_on_resume=True)
async def human_review(ctx: Context, node_input):
    text = ""
    if hasattr(node_input, "parts") and node_input.parts:
        text = "".join(part.text for part in node_input.parts if part.text)
    elif isinstance(node_input, dict) and "parts" in node_input:
        text = "".join(part.get("text", "") for part in node_input["parts"] if part.get("text"))
    else:
        text = str(node_input)
        
    if not ctx.resume_inputs or "approve_plan" not in ctx.resume_inputs:
        ctx.state["pending_plan"] = text
        yield RequestInput(
            interrupt_id="approve_plan",
            message=f"--- PROPOSED SUSTAINABILITY PLAN ---\n{text}\n\nDo you approve this plan? (yes/no)"
        )
        return
        
    user_choice = ctx.resume_inputs["approve_plan"].lower().strip()
    if "yes" in user_choice or "approve" in user_choice:
        approved_plan = ctx.state.get("pending_plan", text)
        yield Event(output=f"✅ **Plan Approved and Saved!**\n\n{approved_plan}")
    else:
        yield Event(output="❌ **Plan Rejected.** Please refine your request or try again.")

# 6. Final Output Node
def final_output(node_input):
    text = ""
    if hasattr(node_input, "parts") and node_input.parts:
        text = "".join(part.text for part in node_input.parts if part.text)
    elif isinstance(node_input, dict) and "parts" in node_input:
        text = "".join(part.get("text", "") for part in node_input["parts"] if part.get("text"))
    else:
        text = str(node_input)

    yield Event(
        content=types.Content(
            role="model",
            parts=[types.Part.from_text(text=text)]
        )
    )
    yield Event(output=text)

# 7. Workflow Construction
root_agent = Workflow(
    name="ecosaver_workflow",
    edges=[
        (START, security_checkpoint),
        (security_checkpoint, {"safe": orchestrator, "unsafe": final_output}),
        (orchestrator, human_review),
        (human_review, final_output)
    ]
)

app = App(
    root_agent=root_agent,
    name="app",
    resumability_config=ResumabilityConfig(is_resumable=True)
)
