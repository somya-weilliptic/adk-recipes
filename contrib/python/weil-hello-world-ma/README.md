# Hello World Multi-Agent

A small Weilliptic-secured multi-agent recipe. The root agent greets the user and delegates to two sub-agents: `roll_agent`, which rolls dice of any size, and `prime_agent`, which checks whether numbers are prime. Each of the three agents has its own Weilliptic identity (`ROOT_AGENT_IDENTITY`, `ROLL_AGENT_IDENTITY` and `PRIME_AGENT_IDENTITY`), and each tool is gated with `@weil_ai.secured_user(...)` on a different service (`it.acme` for the dice, `hr.acme` for the prime check), so the same user can be allowed to use one sub-agent and not the other.

The recipe also shows how an agent-to-agent (A2A) app is built with `to_secure_a2a()`, which verifies signed requests on the way in.

## Weilliptic setup and usage

This recipe uses the [`weil-ai`](https://pypi.org/project/weil-ai/) package. Run the commands below from this folder.

### Prerequisites

Before you run this recipe you need to set up your organization, create a subgroup and generate an agent identity. This is a one-time setup; follow the [Org onboarding guide](https://docs.weilliptic.ai/docs/org-onboarding/) and keep these steps in order:

1. **Set up your org and identity** ([guide](https://docs.weilliptic.ai/docs/org-onboarding/identity-setup)). Log in at console.weilliptic.ai with a connected wallet, open **Admin Panel** and the **Setup Identity** tab. Enter your org's TLD (the guide uses `acme`), keep the default **Key Management** and **Identity** applets, pick the pods (SENATE is always included) and click **Register Organization**, approving each wallet prompt. Then, in the WeilWallet extension, open **Account Details**, click **Link Organization**, select your org, and click **I've linked it — Continue** back in the console.
2. **Create a subgroup** ([guide](https://docs.weilliptic.ai/docs/org-onboarding/team-onboarding)). On the master pod's **Onboard Team** tab, click **Create Subgroup** and fill in the team name, team admin address, admin name and designation. You get a subgroup such as `engg.acme`.
3. **Add an agent** ([guide](https://docs.weilliptic.ai/docs/org-onboarding/add-agents)). With your org selected as the active organization in WeilWallet, click **Add Agent**, enter a name, a description and a purpose (the guide uses "Execution"), and pick the subgroup. When registration finishes, the agent's identity and wallet address are shown **once**; copy the identity.

This recipe has three agents, so add three agents (root, roll and prime) and put their identities in `ROOT_AGENT_IDENTITY`, `ROLL_AGENT_IDENTITY` and `PRIME_AGENT_IDENTITY` (see [Setup](#setup)). `WEIL_IT_SERVICE` (default `it.acme`) and `WEIL_HR_SERVICE` (default `hr.acme`) are the services the dice and prime-check tools are secured for; set them to your own subgroups if they differ.

Save the matching authentication secret key for each identity in `.env` and keep the file private.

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
   ```

   The three `*_AGENT_IDENTITY` values must be real Weilliptic identities; the placeholder `weil_xxxx` is rejected. `WEIL_IT_SERVICE` (default `it.acme`), `WEIL_HR_SERVICE` (default `hr.acme`) and `AGENT_MODEL` (default `openai/gpt-4o`) can be overridden in `.env`; they are read in `app/agent.py`.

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

### Run locally

```bash
uv run adk web
```

Open <http://localhost:8000> and pick `app` from the agent list.

### Run with Docker

```bash
docker build -t weil-hello-world-ma .
grep -vE '^\s*(#|$)|<TODO' .env | sed -E 's/[[:space:]]+#.*$//' > .env.docker
docker run --rm --env-file .env.docker -p 8080:8080 weil-hello-world-ma
```

Open <http://localhost:8080/dev-ui/> and pick `app`. `.env.docker` is `.env` without comments (Docker's `--env-file` does not strip them) and is git-ignored. Credentials are never copied into the image; they come from `--env-file` at run time.

### A2A server

The agent also builds a Weil-secured A2A app, `a2a_app`, which rejects requests that do not carry valid Weil signature headers. It advertises port 8001:

```bash
docker run --rm --env-file .env.docker -p 8001:8001 weil-hello-world-ma \
  uv run uvicorn app.agent:a2a_app --host 0.0.0.0 --port 8001
```
