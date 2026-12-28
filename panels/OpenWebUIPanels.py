"""
title: Interactive Panels
description: In-chat charts, tables, calculators, forms, quizzes, and study tools.
version: 2.0.0

Summary: Render interactive panels.
Behavior: Validate panel payloads and render the supplied HTML.
Name: OpenWebUIPanels.py
Component: OpenWebUI
Maintainer: HomeLab
Execution: Application
Trigger: Open WebUI tool call
Dependencies: Python, FastAPI and Open WebUI
Permissions: Tool execution identity
Inputs: Panel definitions and values
Outputs: HTML response
Logging: Open WebUI runtime
ExitCodes: Returns a response or raises an exception
SideEffects: Renders interactive content
Recovery: Republish the previous tool release
Parameters: Panel data supplied by the tool caller
Example: Publish with Publish-OpenWebUIPanels.ps1
"""

import json
import math

from fastapi.responses import HTMLResponse

PANEL_TEMPLATE = "__OPEN_WEBUI_PANEL_TEMPLATE__"
KINDS = {"chart", "comparison", "calculator", "checklist", "flashcards", "form", "quiz", "wave"}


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


def _slider(item):
    label, initial, minimum, maximum, step = _rows(item, 5, 5)
    initial, minimum, maximum, step = map(_number, (initial, minimum, maximum, step))
    if not minimum <= initial <= maximum or not 0 < step <= maximum - minimum:
        raise ValueError("A slider has invalid bounds or step.")
    return _text(label, 65), initial, minimum, maximum, step


def _chart(panel, result):
    variant = panel.get("variant", "bar")
    if variant not in ("bar", "line", "donut", "scatter"):
        raise ValueError("Chart variant must be bar, line, donut, or scatter.")
    result["variant"] = variant
    result["unit"] = _text(panel["unit"], 20) if panel.get("unit") else ""
    if variant == "line":
        labels = [_text(label, 65) for label in _rows(panel["labels"], 2, 24)]
        result["labels"] = labels
        result["series"] = [
            (_text(name, 65), [_number(value) for value in _rows(values, len(labels), len(labels))])
            for name, values in _rows(panel["series"], 1, 4)
        ]
        return result
    items = _rows(panel["items"], 1, 24)
    if variant == "scatter":
        result["items"] = [(_text(label, 65), _number(x), _number(y)) for label, x, y in items]
    else:
        result["items"] = [(_text(label, 65), _number(value)) for label, value in items]
        if variant == "donut" and (
            any(value < 0 for _, value in result["items"]) or not any(value for _, value in result["items"])
        ):
            raise ValueError("A donut requires nonnegative values with a positive total.")
    return result


def _form_field(field):
    kind = field["kind"]
    label = _text(field["label"], 65)
    value = field.get("value", "")
    result = {"kind": kind, "label": label}
    if kind in ("select", "radio", "segmented"):
        result["options"] = options = [_text(option, 65) for option in _rows(field["options"], 2, 10)]
        result["value"] = value if value in options else options[0]
    elif kind == "range":
        _, *bounds = _slider([label, value, field["min"], field["max"], field.get("step", 1)])
        result["value"], result["min"], result["max"], result["step"] = bounds
    elif kind == "checkbox":
        result["value"] = value is True
    elif kind == "number":
        result["value"] = _number(value) if value != "" else ""
    elif kind in ("text", "textarea", "date", "password"):
        result["value"] = _text(value, 500) if value and kind != "password" else ""
    else:
        raise ValueError("Unknown form control.")
    return result


def _validate_panel(panel):
    kind = panel["type"]
    if kind not in KINDS:
        raise ValueError("Choose a documented panel type.")
    result = {"type": kind, "title": _text(panel["title"], 65)}
    if panel.get("description"):
        result["description"] = _text(panel["description"])
    if kind == "chart":
        return _chart(panel, result)
    if kind == "wave":
        return result
    if kind == "form":
        result["fields"] = [_form_field(field) for field in _rows(panel["fields"], 1, 12)]
        return result
    if kind == "quiz":
        result["items"] = []
        for question, answers, correct in _rows(panel["items"], 1, 8):
            options = [_text(answer) for answer in _rows(answers, 2, 6)]
            if type(correct) is not int or not 0 <= correct < len(options):
                raise ValueError("Quiz answer indexes are zero-based.")
            result["items"].append((_text(question), options, correct))
        return result
    if kind == "comparison":
        columns = [_text(label, 65) for label in _rows(panel["columns"], 2, 6)]
        result["columns"] = columns
        result["rows"] = [
            [_text(cell) if isinstance(cell, str) else _number(cell) for cell in _rows(row, len(columns), len(columns))]
            for row in _rows(panel["rows"], 1, 30)
        ]
        return result
    items = _rows(panel["items"], 1, 16)
    if kind == "flashcards":
        result["items"] = [(_text(question), _text(answer, 500)) for question, answer in items]
    elif kind == "checklist":
        result["items"] = [_text(item) for item in items]
    else:
        result["items"] = [_slider(item) for item in _rows(items, 1, 5)]
        operation = panel.get("operation", "sum")
        if operation not in ("sum", "product"):
            raise ValueError("Calculator operation must be sum or product.")
        result["operation"] = operation
        result["result"] = _text(panel.get("result", "Result"), 65)
        result["unit"] = _text(panel["unit"], 20) if panel.get("unit") else ""
    return result


class Tools:
    def show_interactive_panels(self, title: str, panels_json: str, layout: str = "tabs"):
        """Show interactive panels inside the current chat.

        :param title: Short title for the complete set of panels.
        :param panels_json: JSON array as a string. Each panel has type, title, and optional description.
          chart: variant "bar" (default) or "donut" with items [["Label", value], ...]; "scatter" with items [["Label", x, y], ...]; "line" with labels ["x1", "x2", ...] and series [["Name", [y1, y2, ...]], ...]. Optional unit.
          comparison: columns ["Option", "Cost", ...] and rows [["Train", 80, ...], ...]. Includes filtering and sorting.
          calculator: items [["Label", initial, minimum, maximum, step], ...], operation "sum" or "product", result "Total", optional unit "USD".
          checklist: items ["Pack a bag", ...]. Includes checkboxes and progress.
          flashcards: items [["Question?", "Answer"], ...]. Includes flip and previous/next controls.
          quiz: items [["Question?", ["Option A", "Option B"], correctIndex], ...]. Correct index starts at 0.
          form: fields [{"kind":"text","label":"Name","value":"Alex"}, ...]. Supported kinds: text, textarea, number, password, date, checkbox, radio, segmented, select, range. Selection fields take options. Range takes value, min, max, and optional step. Password values are never prefilled or echoed.
          wave: live sine graph with amplitude, frequency, and phase sliders. No extra fields.
        :param layout: "tabs" for a compact board or "stack" for separate cards in reading order.
        """
        try:
            if len(panels_json) > 20000:
                raise ValueError("Reduce the length of the panel data.")
            if layout not in ("tabs", "stack"):
                raise ValueError("Layout must be tabs or stack.")
            panels = [_validate_panel(panel) for panel in _rows(json.loads(panels_json), 1, 12)]
            data = json.dumps({"title": _text(title, 80), "panels": panels, "layout": layout}, allow_nan=False)
        except (ValueError, TypeError, KeyError, RecursionError) as error:
            return {"error": f"Invalid interactive panel data: {error}"}

        # JSON stays inert even when a value contains an HTML closing tag.
        html = PANEL_TEMPLATE.replace("__PANEL_DATA__", data.replace("<", r"\u003c"), 1)
        return (
            HTMLResponse(html, headers={"Content-Disposition": "inline"}),
            {"shown": [panel["type"] for panel in panels]},
        )
