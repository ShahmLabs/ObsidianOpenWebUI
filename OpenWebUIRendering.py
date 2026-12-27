"""Summary: Configure rendering and model guidance.
Description: Check or update the local SQLite deployment.
Name: OpenWebUIRendering.py
Component: OpenWebUI
Maintainer: HomeLab
Execution: Application
Trigger: Container invocation
Dependencies: Python and Open WebUI
Permissions: Container database access
Inputs: User settings, model metadata and optional panel source
Outputs: Validation results or updated settings
Logging: Console
ExitCodes: 0 on success, errors exit nonzero
SideEffects: Writes settings unless checking
Recovery: Restore the previous database backup
Parameters: --check validates, --publish-panels publishes injected content. Default updates preferences.
Example: python OpenWebUIRendering.py --check"""
"""Apply rendering preferences to the local Open WebUI SQLite deployment."""

import argparse
import asyncio
import json
import sqlite3
import time

MODELS = (
    "qwen3.5:4b-q4_K_M",
    "DavidAU/Qwen3.8-27B-Turbo-Fable-Cold-Fusion:iq4_xs",
)
INTERFACE = {
    "renderMarkdownInUserMessages": True,
    "renderMarkdownInAssistantMessages": True,
    "detectArtifacts": True,
    "iframeSandboxAllowScripts": True,
    "iframeSandboxAllowSameOrigin": False,
}
TOOL_ID = "interactive_panels"
PREVIOUS_GUIDANCE = r"""Open WebUI response formatting
Write inline LaTeX as $...$ and display equations with $$ on their own lines.
Place math outside code spans and fenced blocks. Escape literal currency dollar signs as \$.
When the user asks for an interactive chart, calculator, simulation, or widget,
or when direct manipulation materially helps explain the result, include one
complete ```html fenced document after the explanation. Use embedded CSS and
JavaScript, labeled controls, and local data so it runs inside Open WebUI
Artifacts without network access or external scripts. Keep ordinary replies
in Markdown."""

PANELS_V1_GUIDANCE = r"""Open WebUI response formatting
Write inline LaTeX as $...$ and display equations with $$ on their own lines.
Place math outside code spans and fenced blocks. Escape literal currency dollar signs as \$.
When an interactive chart, comparison table, calculator, checklist, or flashcards
would help the user, call show_interactive_panels if available. Use only the
relevant panel types and include all requested types in one call. Use sample data
only when appropriate and identify it as sample data. After the tool renders,
briefly explain what to do and continue the chat in Markdown.
For a custom interactive visualization the tool cannot express, or if the tool
is unavailable, include one complete ```html fenced document with embedded CSS,
JavaScript, labeled controls, and local data. It will open in Open WebUI Artifacts.
Keep ordinary replies in Markdown."""

GUIDANCE = r"""Open WebUI response formatting
Write inline LaTeX as $...$ and display equations with $$ on their own lines.
Place math outside code spans and fenced blocks. Escape literal currency dollar signs as \$.
When direct interaction helps, call show_interactive_panels with the relevant
views: bar, line, donut or scatter charts, comparisons, slider calculators,
checklists, flashcards, quizzes, forms, or a live sine graph. Use stacked cards
for a walkthrough with a few views and tabs for a larger set. Only add a board
when useful. Identify sample data and simulations. Keep the accompanying answer concise.
Use native Mermaid for process and architecture diagrams. For drawings,
custom simulations, dashboards and other mini-apps outside the tool schema,
provide one complete ```html Artifact with embedded CSS and JavaScript. Use
neutral light/dark surfaces, clear labeled controls, restrained data colors and
local data. Keep ordinary replies in Markdown."""


async def publish_panels(user_id):
    from open_webui.models.tools import ToolForm, ToolMeta, Tools
    from open_webui.utils.plugin import load_tool_module_by_id
    from open_webui.utils.tools import get_tool_specs

    content = PANEL_SOURCE.replace(
        '"__OPEN_WEBUI_PANEL_TEMPLATE__"', json.dumps(PANEL_HTML), 1
    )
    existing = await Tools.get_tool_by_id(TOOL_ID)
    if existing and existing.user_id != user_id:
        raise SystemExit("Interactive Panels is owned by another user")
    if existing and existing.content == content:
        return
    plugin, manifest, module = await load_tool_module_by_id(TOOL_ID, content=content)
    form = ToolForm(
        id=TOOL_ID,
        name="Interactive Panels",
        content=content,
        meta=ToolMeta(
            description="Show charts, comparison tables, sliders, forms, quizzes, and study tools inside a reply.",
            manifest=manifest,
        ),
    )
    specs = get_tool_specs(plugin)
    if existing:
        updated = form.model_dump(exclude={"id", "access_grants"})
        await Tools.update_tool_by_id(
            TOOL_ID, {**updated, "specs": specs}, user_id=user_id, module=plugin
        )
    else:
        await Tools.insert_new_tool(user_id, form, specs, module=plugin)


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--check", action="store_true")
parser.add_argument("--publish-panels", action="store_true")
args = parser.parse_args()
database = "/app/backend/data/webui.db"
if args.check:
    database = f"file:{database}?mode=ro"

if args.publish_panels:
    with sqlite3.connect(database, timeout=10, uri=args.check) as db:
        admins = db.execute("SELECT id FROM user WHERE role = 'admin'").fetchall()
    if len(admins) != 1:
        raise SystemExit("Expected exactly one local administrator")
    asyncio.run(publish_panels(admins[0][0]))

with sqlite3.connect(database, timeout=10, uri=args.check) as db:
    if not args.check:
        db.execute("BEGIN IMMEDIATE")

    tool = db.execute("SELECT is_active FROM tool WHERE id = ?", (TOOL_ID,)).fetchone()
    if not tool or not tool[0]:
        raise SystemExit("Interactive Panels tool is missing or disabled")

    for model_id in MODELS:
        row = db.execute("SELECT params, meta FROM model WHERE id = ?", (model_id,)).fetchone()
        if row is None:
            raise SystemExit(f"Missing configured model {model_id}")
        params = json.loads(row[0] or "{}")
        meta = json.loads(row[1] or "{}")
        system = params.get("system") or ""
        tool_ids = meta.get("toolIds") or []
        if GUIDANCE not in system or TOOL_ID not in tool_ids:
            if args.check:
                raise SystemExit(f"Missing formatting guidance or tool attachment for {model_id}")
            if GUIDANCE not in system:
                for older in (PANELS_V1_GUIDANCE, PREVIOUS_GUIDANCE):
                    if older in system:
                        system = system.replace(older, GUIDANCE, 1)
                        break
                else:
                    system = f"{system}\n\n{GUIDANCE}" if system else GUIDANCE
            params["system"] = system
            if TOOL_ID not in tool_ids:
                meta["toolIds"] = [*tool_ids, TOOL_ID]
            db.execute(
                "UPDATE model SET params = ?, meta = ?, updated_at = ? WHERE id = ?",
                (json.dumps(params), json.dumps(meta), int(time.time()), model_id),
            )
        print(f"Interactive Panels and formatting guidance: {model_id}")

    admins = db.execute("SELECT id, settings FROM user WHERE role = 'admin'").fetchall()
    if len(admins) != 1:
        raise SystemExit("Expected exactly one local administrator")
    user_id, raw = admins[0]
    settings = json.loads(raw or "{}")
    ui = settings.get("ui") or {}
    if any(ui.get(key) is not value for key, value in INTERFACE.items()):
        if args.check:
            raise SystemExit("Open WebUI interface settings do not match")
        settings["ui"] = {**ui, **INTERFACE}
        db.execute("UPDATE user SET settings = ? WHERE id = ?", (json.dumps(settings), user_id))
    print(f"Interface settings: {INTERFACE}")
