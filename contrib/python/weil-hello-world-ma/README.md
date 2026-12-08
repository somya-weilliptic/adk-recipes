# Hello World Multi-Agent

A small Weilliptic-secured multi-agent recipe. The root agent greets the user and delegates to two sub-agents: `roll_agent`, which rolls dice of any size, and `prime_agent`, which checks whether numbers are prime. Each agent has its own Weilliptic identity, and each tool uses `@weil_ai.secured_user(...)` to check access to its configured subgroup.

The agent can also be served through a Weil-secured agent-to-agent (A2A) app.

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

This recipe has three agents, so add three agents (root, roll and prime) and put their identities in `ROOT_AGENT_IDENTITY`, `ROLL_AGENT_IDENTITY` and `PRIME_AGENT_IDENTITY`, and their secret keys in `ROOT_AGENT_SECRET_KEY`, `ROLL_AGENT_SECRET_KEY` and `PRIME_AGENT_SECRET_KEY` (see [Setup](#setup)). Set `ROLL_TOOL_SERVICE` and `PRIME_TOOL_SERVICE` to the subgroups allowed to use each tool.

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
   OPENAI_API_KEY=<your-openai-api-key>
   ROLL_AGENT_IDENTITY=weil_<your-identity>
   ROLL_AGENT_SECRET_KEY=<your-roll-agent-auth-secret-key>
   PRIME_AGENT_IDENTITY=weil_<your-identity>
   PRIME_AGENT_SECRET_KEY=<your-prime-agent-auth-secret-key>
   ROOT_AGENT_IDENTITY=weil_<your-identity>
   ROOT_AGENT_SECRET_KEY=<your-root-agent-auth-secret-key>
   ROLL_TOOL_SERVICE=<your-roll-tool-subgroup>
   PRIME_TOOL_SERVICE=<your-prime-tool-subgroup>
   ```

   The three `*_AGENT_IDENTITY` values must be real Weilliptic identities; the placeholder `weil_xxxx` is rejected. `AGENT_MODEL` defaults to `openai/gpt-4o` and can be changed in `.env`.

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
| `OPENAI_API_KEY` | OpenAI API key, read by LiteLLM for `openai/...` models. |
| `ROLL_AGENT_IDENTITY` | Weilliptic identity of the roll agent. |
| `ROLL_AGENT_SECRET_KEY` | Hex-encoded authentication secret key for this identity. |
| `PRIME_AGENT_IDENTITY` | Weilliptic identity of the prime agent. |
| `PRIME_AGENT_SECRET_KEY` | Hex-encoded authentication secret key for this identity. |
| `ROOT_AGENT_IDENTITY` | Weilliptic identity of the root agent. |
| `ROOT_AGENT_SECRET_KEY` | Hex-encoded authentication secret key for this identity. |
| `ROLL_TOOL_SERVICE` | Subgroup allowed to use the dice tool. |
| `PRIME_TOOL_SERVICE` | Subgroup allowed to use the prime-check tool. |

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
docker build -t weil-hello-world-ma .
docker run --rm --env-file .env -p 8080:8080 weil-hello-world-ma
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
a2a_app = weil_root_agent.to_secure_a2a(host="127.0.0.1", port=8001)
```

Start the server:

```bash
uv run uvicorn app.agent:a2a_app --host 0.0.0.0 --port 8001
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
