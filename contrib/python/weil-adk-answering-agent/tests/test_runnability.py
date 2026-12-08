# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
"""Runnability tests for the recipe."""

from unittest.mock import patch

from weil_wallet.wallet import PrivateKey, Wallet


def test_agent_runnability(monkeypatch) -> None:
    """Verify agent.py imports and defines the expected globals."""
    monkeypatch.setenv("GITHUB_TOKEN", "test-token")
    monkeypatch.setenv(
        "VERTEXAI_DATASTORE_ID",
        "projects/p/locations/global/collections/c/dataStores/d",
    )
    monkeypatch.setenv("WEIL_ADK_TEAM_AGENT_SECRET_KEY", "a1b2c3d4e5f6xxxxxxx")
    wallet = Wallet.from_private_key_and_address(
        PrivateKey.from_hex("11" * 32), "0x" + "11" * 20
    )

    with patch("weil_wallet.WeilClient.get_agent_wallet", return_value=wallet):
        import app.agent

    assert app.agent.app.root_agent is not None
    assert app.agent.app is not None
