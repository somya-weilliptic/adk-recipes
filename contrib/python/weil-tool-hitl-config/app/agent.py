import weil_ai
from google.adk import Agent
from google.adk.models.lite_llm import LiteLlm
from google.adk.tools.long_running_tool import LongRunningFunctionTool
from google.genai import types

from app.config import (
    AGENT_MODEL,
    WEIL_AGENT_IDENTITY,
    WEIL_AGENT_SECRET_KEY,
    WEIL_SERVICE,
)
from app.tools import ask_for_approval, reimburse


@weil_ai.agent(
    identity=WEIL_AGENT_IDENTITY, secret_key=WEIL_AGENT_SECRET_KEY, verify=False
)
def create_root_agent() -> Agent:
    return Agent(
        name="reimbursement_agent",
        model=LiteLlm(model=AGENT_MODEL),
        instruction="""
      You are an agent whose job is to handle the reimbursement process for
      the employees. If the amount is less than $100, you will automatically
      approve the reimbursement.

      If the amount is greater than $100, you will
      ask for approval from the manager. If the manager approves, you will
      call reimburse() to reimburse the amount to the employee. If the manager
      rejects, you will inform the employee of the rejection.
""",
        tools=[reimburse, LongRunningFunctionTool(func=ask_for_approval)],
        generate_content_config=types.GenerateContentConfig(temperature=0.1),
    )


weil_root_agent = create_root_agent()
# Configure agent hooks and the inbound secured A2A permission scope.
weil_root_agent.setup_secure_a2a(service=WEIL_SERVICE)

app = weil_root_agent.app()
