"""Apply rendering preferences to the local Open WebUI SQLite deployment."""

import argparse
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
GUIDANCE = r"""Open WebUI response formatting
Write inline LaTeX as $...$ and display equations with $$ on their own lines.
Place math outside code spans and fenced blocks. Escape literal currency dollar signs as \$.
When the user asks for an interactive chart, calculator, simulation, or widget,
or when direct manipulation materially helps explain the result, include one
complete ```html fenced document after the explanation. Use embedded CSS and
JavaScript, labeled controls, and local data so it runs inside Open WebUI
Artifacts without network access or external scripts. Keep ordinary replies
in Markdown."""

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--check", action="store_true")
args = parser.parse_args()
database = "/app/backend/data/webui.db"
if args.check:
    database = f"file:{database}?mode=ro"

with sqlite3.connect(database, timeout=10, uri=args.check) as db:
    if not args.check:
        db.execute("BEGIN IMMEDIATE")

    for model_id in MODELS:
        row = db.execute("SELECT params FROM model WHERE id = ?", (model_id,)).fetchone()
        if row is None:
            raise SystemExit(f"Missing configured model {model_id}")
        params = json.loads(row[0] or "{}")
        system = params.get("system") or ""
        if GUIDANCE not in system:
            if args.check:
                raise SystemExit(f"Missing formatting guidance for {model_id}")
            params["system"] = f"{system}\n\n{GUIDANCE}" if system else GUIDANCE
            db.execute(
                "UPDATE model SET params = ?, updated_at = ? WHERE id = ?",
                (json.dumps(params), int(time.time()), model_id),
            )
        print(f"Formatting guidance: {model_id}")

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
