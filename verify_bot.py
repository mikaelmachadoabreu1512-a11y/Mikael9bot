import ast
import re
from pathlib import Path

source = Path("main.py").read_text(encoding="utf-8")
ast.parse(source)
mapping = re.search(r"E\s*=\s*(\{.*?\n\})", source, re.S)
values = ast.literal_eval(mapping.group(1))
used = set(re.findall(r"E\[['\"]([^'\"]+)['\"]\]", source))
missing = used - set(values)
bad = {name: value for name, value in values.items() if not value or re.fullmatch(r"<:[A-Za-z0-9_]+:\d{18,20}>", value)}
button_keys = set(re.findall(r"emoji=E\[[\"']([^\"']+)[\"']\]", source))
empty_buttons = {key for key in button_keys if not values.get(key)}
if missing or empty_buttons or bad:
    raise SystemExit(f"Missing keys: {missing}; empty button emojis: {empty_buttons}; empty/custom values: {bad}")
print(f"OK: {len(used)} keys referenced; {len(button_keys)} button emojis verified; all interface symbols are native and non-empty.")
