"""Entry point for the recipe: the docs updater is the root agent.

The release analyzer is a second, independent agent in
``app/adk_release_analyzer``; run it with
``python -m app.adk_release_analyzer.main``.
"""

from app.adk_docs_updater import agent as docs_updater

weil_root_agent = docs_updater.weil_root_agent
app = docs_updater.app
