"""
title: Interactive Panels
description: In-chat charts, comparison tables, calculators, checklists, and flashcards.
version: 1.0.0
"""

import json
import math

from fastapi.responses import HTMLResponse

PANEL_TEMPLATE = "__OPEN_WEBUI_PANEL_TEMPLATE__"
KINDS = {"chart", "comparison", "calculator", "checklist", "flashcards"}


def _text(value, limit=220):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"Use nonempty text of up to {limit} characters.")
    return value


def _number(value):
    if type(value) not in (int, float) or abs(value) > 1e12 or not math.isfinite(value):
        raise ValueError("Use finite numbers between -1 trillion and 1 trillion.")
    return value


def _rows(rows, low, high):
    if not isinstance(rows, list) or not low <= len(rows) <= high:
        raise ValueError(f"Use between {low} and {high} rows.")
    return rows


def _validate_panel(panel):
    kind = panel["type"]
    if kind not in KINDS:
        raise ValueError("Choose one of the five documented panel types.")
    result = {"type": kind, "title": _text(panel["title"], 65)}
    if kind == "comparison":
        columns = [_text(label, 65) for label in _rows(panel["columns"], 2, 6)]
        result["columns"] = columns
        result["rows"] = [
            [_text(cell) if isinstance(cell, str) else _number(cell) for cell in _rows(row, len(columns), len(columns))]
            for row in _rows(panel["rows"], 1, 30)
        ]
        return result
    items = _rows(panel["items"], 1, 16)
    if kind == "chart":
        result["items"] = [(_text(label, 65), _number(value)) for label, value in items]
    elif kind == "flashcards":
        result["items"] = [(_text(question), _text(answer, 500)) for question, answer in items]
    elif kind == "checklist":
        result["items"] = [_text(item) for item in items]
    else:
        result["items"] = []
        for label, initial, minimum, maximum, step in _rows(items, 1, 5):
            initial, minimum, maximum, step = map(_number, (initial, minimum, maximum, step))
            if not minimum <= initial <= maximum or not 0 < step <= maximum - minimum:
                raise ValueError("A calculator slider has invalid bounds or step.")
            result["items"].append((_text(label, 65), initial, minimum, maximum, step))
        operation = panel.get("operation", "sum")
        if operation not in ("sum", "product"):
            raise ValueError("Calculator operation must be sum or product.")
        result["operation"] = operation
        result["result"] = _text(panel.get("result", "Result"), 65)
        result["unit"] = _text(panel["unit"], 20) if panel.get("unit") else ""
    return result


class Tools:
    def show_interactive_panels(self, title: str, panels_json: str):
        """Show one interactive panel or a tabbed set inside the current chat. Each type can be used once.

        :param title: Short title for the complete set of panels.
        :param panels_json: JSON array as a string. Each panel has type and title.
          chart: items [["Label", value], ...]. Includes sorting.
          comparison: columns ["Option", "Cost", ...] and rows [["Train", 80, ...], ...]. Includes filtering and sorting.
          calculator: items [["Label", initial, minimum, maximum, step], ...], operation "sum" or "product", result "Total", optional unit "USD".
          checklist: items ["Pack a bag", ...]. Includes checkboxes and progress.
          flashcards: items [["Question?", "Answer"], ...]. Includes flip and previous/next controls.
        """
        try:
            if len(panels_json) > 20000:
                raise ValueError("Reduce the length of the panel data.")
            panels = [_validate_panel(panel) for panel in _rows(json.loads(panels_json), 1, 5)]
            if len({panel["type"] for panel in panels}) != len(panels):
                raise ValueError("Use each panel type once.")
            data = json.dumps({"title": _text(title, 80), "panels": panels}, allow_nan=False)
        except (ValueError, TypeError, KeyError) as error:
            return {"error": f"Invalid interactive panel data: {error}"}

        # JSON stays inert even when a value contains an HTML closing tag.
        html = PANEL_TEMPLATE.replace("__PANEL_DATA__", data.replace("<", r"\u003c"), 1)
        return (
            HTMLResponse(html, headers={"Content-Disposition": "inline"}),
            {"shown": [panel["type"] for panel in panels]},
        )
