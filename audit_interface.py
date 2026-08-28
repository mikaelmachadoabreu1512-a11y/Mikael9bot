"""Auditoria estática da interface Discord antes de publicar o bot."""
import ast
import re
from pathlib import Path

source = Path("main.py").read_text(encoding="utf-8")
tree = ast.parse(source)

if re.search(r"<:[A-Za-z0-9_]+:\d{18,20}>", source):
    raise SystemExit("Há emoji personalizado/ID externo na interface.")

mapping = re.search(r"E\s*=\s*(\{.*?\n\})", source, re.S)
values = ast.literal_eval(mapping.group(1))
empty = [name for name, value in values.items() if not value]
if empty:
    raise SystemExit(f"Símbolos vazios: {empty}")

class_bases = {
    node.name: {getattr(base, "id", None) or getattr(base, "attr", None) for base in node.bases}
    for node in tree.body if isinstance(node, ast.ClassDef)
}
unsafe_views = [name for name, bases in class_bases.items() if "View" in bases and name != "SafeView"]
if unsafe_views:
    raise SystemExit(f"Views sem proteção: {unsafe_views}")

for snippet in ('child.emoji = None', 'option.emoji = None', 'item.emoji = None', '@bot.tree.error'):
    if snippet not in source:
        raise SystemExit(f"Proteção obrigatória ausente: {snippet}")

required_defers = {
    "open_ticket", "ContentRedeemModal.on_submit", "GeneralRedeemModal.on_submit",
    "EventTeamModal.on_submit", "EventTeamCodeModal.on_submit", "SensiModal.on_submit",
    "TicketConfigView.send", "RedeemChannelView.send", "SensiConfigView.send",
    "EventConfigView.publish", "CallConfigView.send", "StaffConfigView.send",
    "CallConfirmView.create", "AIReportView.show_summary", "AIPunishModal.on_submit",
}

found = set()
for node in tree.body:
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        if node.name == "open_ticket" and "await i.response.defer" in ast.unparse(node):
            found.add("open_ticket")
    if isinstance(node, ast.ClassDef):
        for method in node.body:
            if isinstance(method, ast.AsyncFunctionDef):
                key = f"{node.name}.{method.name}"
                if key in required_defers and "await i.response.defer" in ast.unparse(method):
                    found.add(key)

missing = required_defers - found
if missing:
    raise SystemExit(f"Interações sem confirmação imediata: {sorted(missing)}")

print(f"OK: {len(values)} símbolos simples, nenhuma View insegura, componentes sem emoji técnico e {len(found)} fluxos lentos confirmam a interação primeiro.")
