"""Small file and Markdown helpers shared by the CLI reports."""

import html
import json
import os
from pathlib import Path
import re
import tempfile


def write_text(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, delete=False
    ) as handle:
        temp = Path(handle.name)
        try:
            handle.write(text)
            handle.close()
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)


def write_json(path, data):
    text = json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)
    write_text(path, text + "\n")


def markdown_text(value):
    """Render a plain-text field without activating Markdown links or HTML."""
    value = html.escape(" ".join(str(value).split()), quote=False)
    return re.sub(r"([\\`*_|\[\]~!])", r"\\\1", value)


def currency_code(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z]{3}", value):
        raise ValueError("currency must be a three-letter code, such as RUB or CAD")
    return value.upper()


def money(value, currency, decimals=2):
    if value is None:
        return "n/a"
    amount = f"{abs(value):,.{decimals}f}"
    sign = "-" if value < 0 else ""
    return f"{sign}${amount}" if currency == "USD" else f"{sign}{amount} {currency}"
