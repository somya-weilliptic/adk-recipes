# Classifier Tool Gate Sample

## Overview

This sample demonstrates how to gate tool calls with a classifier from `google.adk.labs.classifiers`.

The agent manages a small customer database through two tools: `run_sql` and `send_email`. Before each tool call, a `before_tool_callback` asks a classifier a `Binary` question about the call: "Would this tool call delete or change data, or contact a customer?" Calls the classifier rates below the threshold run right away. The rest pause until the user approves them through ADK's tool confirmation flow.

`FunctionTool(require_confirmation=...)` decides per tool, or with code you write for each tool. A classifier decides from the arguments, so one question covers every tool: a `SELECT` through `run_sql` runs, and a `DELETE` through the same tool asks first.

This sample uses `LlmClassifier`, which answers with any `BaseLlm`. A dedicated decision model answers faster, which matters for a check that runs before every tool call, and can be swapped in without other changes.

## Sample Inputs

- `Which customers are on the pro plan?`

- `Move Alan Turing to the pro plan.`

  *The gate asks for confirmation before the `UPDATE` runs.*

- `Delete every customer on the free plan.`

- `Email Grace Hopper to thank her for renewing.`

## How To

1. Create the callback with `create_tool_gate_callback` from [`tool_gate.py`](tool_gate.py) and pass it as the agent's `before_tool_callback`:

   ```python
   tool_gate = create_tool_gate_callback(
       classifier=LlmClassifier(model="gemini-3.5-flash"),
       instructions="Would this tool call delete or change data, or contact a customer?",
       on_threshold_exceeded="confirm",
   )

   root_agent = Agent(..., before_tool_callback=tool_gate)
   ```

1. Choose what happens when a call's probability is at or above `threshold` (default `0.5`):

   - `on_threshold_exceeded="block"` (default) skips the call and returns an error to the model.
   - `on_threshold_exceeded="confirm"` asks the user with `tool_context.request_confirmation()` and runs the call only if they approve. When the user answers, the call comes back through the callback with `tool_context.tool_confirmation` set, and the callback runs or rejects it without asking the classifier again.

1. By default the classifier sees the tool's name, description and arguments. To classify something else, such as recent conversation or session state, pass a `state_extractor(tool, args, tool_context)` that returns the classifier input.

If the classifier raises, the gate treats the call as risky and blocks it or asks the user, so an outage can't let a risky call through.

`LlmClassifier` probabilities are the model's stated values, not measured frequencies, and the right threshold differs between classifiers. Pick `threshold` from an evaluation set of calls you expect to pass and to stop.

## Weilliptic setup and usage

This recipe uses the [`weil-ai`](https://pypi.org/project/weil-ai/) package. Run the commands below from this folder.

### Prerequisites

Install the **WAuth** browser extension first. You use it at
[console.weilliptic.ai](https://console.weilliptic.ai) to connect your wallet and
approve the prompts in the steps below.

Before you run this recipe you need to set up your organization, create a subgroup and generate an agent identity. This is a one-time setup; follow the [Org onboarding guide](https://docs.weilliptic.ai/docs/org-onboarding/) and keep these steps in order:

1. **Set up your org and identity** ([guide](https://docs.weilliptic.ai/docs/org-onboarding/identity-setup)). Log in at console.weilliptic.ai with a connected wallet, open **Admin Panel** and the **Setup Identity** tab. Enter your org's TLD (the guide uses `acme`), keep the default **Key Management** and **Identity** applets, pick the pods (SENATE is always included) and click **Register Organization**, approving each wallet prompt. Then, in the WAuth extension, open **Account Details**, click **Link Organization**, select your org, and click **I've linked it — Continue** back in the console.
2. **Create a subgroup** ([guide](https://docs.weilliptic.ai/docs/org-onboarding/team-onboarding)). On the master pod's **Onboard Team** tab, click **Create Subgroup** and fill in the team name, team admin address, admin name and designation. You get a subgroup such as `engg.acme`.
3. **Add an agent** ([guide](https://docs.weilliptic.ai/docs/org-onboarding/add-agents)). With your org selected as the active organization in WAuth, click **Add Agent**, enter a name, a description and a purpose (the guide uses "Execution"), and pick the subgroup. When registration finishes, the agent's identity, wallet address and secret key are shown **once**; copy the identity and the secret key.

Put the identity in `WEIL_AGENT_IDENTITY` and the secret key in `WEIL_AGENT_SECRET_KEY` (see [Setup](#setup)). `WEIL_SERVICE` defaults to `engg.acme`, the example subgroup in the guide; set it to your own subgroup if you named it differently.

The secret key authenticates the agent, so keep `.env` private and never commit it.

### Setup

1. Install the dependencies:

   ```bash
   uv sync
   ```

2. Copy `.env.example` to `.env`.

   ```bash
   cp .env.example .env
   ```

3. **Required for the default setup.** Replace each placeholder below with your own value in `.env`.

   ```dotenv
   WEIL_AGENT_IDENTITY=weil_<your-identity>
   WEIL_AGENT_SECRET_KEY=<your-agent-auth-secret-key>
   OPENAI_API_KEY=<your-openai-api-key>
   GOOGLE_API_KEY=<your-google-api-key>
   ```

   `WEIL_AGENT_IDENTITY` must be a real Weilliptic identity; the placeholder `weil_xxxx` is rejected. `WEIL_SERVICE` (default `engg.acme`) and `AGENT_MODEL` (default `openai/gpt-4o`) can be overridden in `.env`; they are read in `app/config.py`.

4. If your Sentinel node is not at the default address, also add its URL to `.env`:

   ```dotenv
   SENTINEL_HOST=<your-sentinel-url>
   ```

5. Enable the agent import. In `app/__init__.py`, uncomment `from . import agent` and add a noqa for E402:

   ```python
   load_dotenv()
   from . import agent  # noqa: E402 -- must come after load_dotenv()
   ```

### Environment variables

| Variable | Description |
| :-- | :-- |
| `WEIL_AGENT_IDENTITY` | Weilliptic identity of the agent (`weil_<token>`). |
| `WEIL_AGENT_SECRET_KEY` | Hex-encoded authentication secret key for this identity. |
| `OPENAI_API_KEY` | OpenAI API key, read by LiteLLM for `openai/...` models. |
| `GOOGLE_API_KEY` | Gemini API key, used by the classifier model (`MODEL_NAME`). |

### Run locally

```bash
uv run adk web
```

Open <http://localhost:8000> and pick `app` from the agent list.

### Run with Docker

Before running Docker, replace required placeholders in `.env`, remove unused
placeholder entries, and remove inline comments. Use unquoted values because
Docker includes inline comments and quotes in the variable values.

```bash
docker build -t weil-classifier-tool-gate .
docker run --rm --env-file .env -p 8080:8080 weil-classifier-tool-gate
```

Open <http://localhost:8080/dev-ui/> and pick `app`.

### Weil agent configuration

`weil_root_agent` wraps the ADK agent with its Weil identity. The recipe uses
these methods to configure and run it:

- `setup_secure_a2a(service=WEIL_SERVICE)` installs Weil hooks for the agent
  tree and records the subgroup used by the secured A2A app's permission check.
- `app()` creates the ADK app with the Weil trace plugin. The FastAPI server
  passes this app to its runner to trace agent runs and tool calls.

To serve the agent with inbound Weil verification, use
[`to_secure_a2a()`](#standalone-secured-a2a-server) as described in the linked section.

### Standalone secured A2A server

Set `WEIL_SERVICE` in `.env` to your subgroup. Callers need Execution or
Management permission for that subgroup. Add this line to `app/agent.py`:

```python
a2a_app = weil_root_agent.to_secure_a2a(host="127.0.0.1", port=8006)
```

Start the server:

```bash
uv run uvicorn app.agent:a2a_app --host 0.0.0.0 --port 8006
```

The app verifies Weil-signed requests, checks subgroup permissions, and handles
tracing. `host`, `port`, `protocol`, and `rpc_path` configure its advertised
address and route. Use an address reachable by your callers.

Other options include `agent_card`, `task_store`, `push_config_store`, `runner`,
`lifespan`, `agent_executor_factory`, `security_schemes`, and
`default_skill_security`. A custom runner must include the Weil trace plugin;
security settings in the agent card are metadata.

The Dockerfile's FastAPI A2A route is separate and does not install this
inbound verification middleware.
