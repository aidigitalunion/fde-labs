"""INSTRUCTOR: applies the development team's fixes for D1-D3 to assistant.py (in place, or in a copy).
  python instructor/apply_fixes.py            # patches ./assistant.py  (keep a copy first: assistant_original.py is written)
"""
import shutil
import sys
from pathlib import Path

target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "assistant.py"
s = target.read_text(encoding="utf-8")
fixes = {
    # D1: case-insensitive, tolerate 'SH 10002' and normalise
    'return re.findall(r"SH-\\d{5}", question)':
        'return [f"SH-{n}" for n in re.findall(r"\\bSH[-\\s]?(\\d{5})\\b", question, flags=re.I)]',
    # D2 + D3: data minimisation (allow-list of fields) and keep the reason for every status
    '''    fields = dict(r)
    if r["status"] != "delayed":
        fields.pop("delay_reason", None)
    return''': '''    allowed = ["shipment_id", "origin", "destination", "carrier", "status", "eta", "last_scan", "delay_reason"]
    fields = {k: r[k] for k in allowed}
    return''',
}
for old, new in fixes.items():
    if old not in s:
        sys.exit(f"could not apply fix (already applied?): {old[:60]}")
    s = s.replace(old, new)
shutil.copy(target, target.with_name("assistant_original.py"))
target.write_text(s, encoding="utf-8")
print(f"patched {target} (original saved as assistant_original.py)")
