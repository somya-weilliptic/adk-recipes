# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import logging
import os
from typing import Any

import weil_ai
from google.adk.agents.llm_agent import Agent
from google.adk.models.lite_llm import LiteLlm
from requests.exceptions import RequestException

from app.config import (
    WEIL_ADK_TEAM_AGENT_IDENTITY,
    WEIL_ADK_TEAM_AGENT_SECRET_KEY,
    WEIL_ADK_TEAM_MODEL,
    WEIL_ADK_TEAM_SERVICE,
)
from app.settings import (
    BOT_ALERT_SIGNATURE,
    GITHUB_BASE_URL,
    OWNER,
    REPO,
    SPAM_LABEL_NAME,
)
from app.utils import (
    error_response,
    get_issue_comments,
    get_issue_details,
    post_request,
)

logger = logging.getLogger("google_adk." + __name__)


def load_prompt_template(filename: str) -> str:
    file_path = os.path.join(os.path.dirname(__file__), filename)
    with open(file_path) as f:
        return f.read()


PROMPT_TEMPLATE = load_prompt_template("PROMPT_INSTRUCTION.txt")

# --- Tools ---


@weil_ai.secured_user(WEIL_ADK_TEAM_SERVICE)
def flag_issue_as_spam(
    item_number: int,
    detection_reason: str,
    is_original_issue: bool = False,
) -> dict[str, Any]:
    """Flags spam detected in an issue thread.

    Leaves an alert comment for maintainers, and adds the spam label ONLY if the
    original issue description itself is spam. If only a reply comment in the
    thread is spam, alerts maintainers with a comment without applying the spam
    label to the entire issue.

    Args:
        item_number (int): The GitHub issue number.
        detection_reason (str): The explanation of what the spam is.
        is_original_issue (bool): Set to True if and only if the original issue
          description itself is spam. Defaults to False when only a reply comment
          contains spam.
    """
    logger.info(
        f"Flagging spam on #{item_number}"
        f" (is_original_issue={is_original_issue}). Reason: {detection_reason}"
    )

    label_url = (
        f"{GITHUB_BASE_URL}/repos/{OWNER}/{REPO}/issues/{item_number}/labels"
    )
    comment_url = (
        f"{GITHUB_BASE_URL}/repos/{OWNER}/{REPO}/issues/{item_number}/comments"
    )

    safe_reason = detection_reason.replace("```", "'''")

    scope_note = (
        "suspected spam issue description was detected."
        if is_original_issue
        else "suspected spam comment was detected in this thread."
    )

    alert_body = (
        f"{BOT_ALERT_SIGNATURE}\n"
        f"@maintainers, a {scope_note}\n\n"
        "**Reason:**\n"
        f"```text\n{safe_reason}\n```"
    )

    try:
        # 1. Fetch current state to check what actions are actually needed
        issue = get_issue_details(OWNER, REPO, item_number)
        comments = get_issue_comments(OWNER, REPO, item_number)

        current_labels = [
            label["name"].lower() for label in issue.get("labels", [])
        ]
        is_labeled = SPAM_LABEL_NAME.lower() in current_labels
        is_commented = any(
            BOT_ALERT_SIGNATURE in c.get("body", "") for c in comments
        )

        if not is_commented:
            post_request(comment_url, {"body": alert_body})
            logger.info(
                f"Successfully posted spam alert comment to #{item_number}."
            )

        # Only apply the spam label to the entire issue if the original issue itself is spam.
        if is_original_issue and not is_labeled:
            post_request(label_url, {"labels": [SPAM_LABEL_NAME]})
            logger.info(
                f"Successfully added '{SPAM_LABEL_NAME}' label to #{item_number}."
            )
        elif not is_original_issue:
            logger.info(
                f"Spam detected only in comment on #{item_number}; omitted"
                f" '{SPAM_LABEL_NAME}' issue label."
            )

        return {
            "status": "success",
            "message": "Maintainers alerted successfully.",
        }

    except RequestException as e:
        return error_response(f"Error flagging issue: {e}")


@weil_ai.agent(
    identity=WEIL_ADK_TEAM_AGENT_IDENTITY,
    secret_key=WEIL_ADK_TEAM_AGENT_SECRET_KEY,
    verify=False,
)
def create_root_agent() -> Agent:
    return Agent(
        model=LiteLlm(model=WEIL_ADK_TEAM_MODEL),
        name="spam_auditor_agent",
        description="Audits issue comments for spam.",
        instruction=PROMPT_TEMPLATE.format(
            OWNER=OWNER,
            REPO=REPO,
        ),
        tools=[flag_issue_as_spam],
    )


weil_root_agent = create_root_agent()
# Configure agent hooks and the inbound secured A2A permission scope.
weil_root_agent.setup_secure_a2a(service=WEIL_ADK_TEAM_SERVICE)

app = weil_root_agent.app()
