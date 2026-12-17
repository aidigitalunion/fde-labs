"""Small helpers shared by the Module 1 scripts."""
import csv
import shutil
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE / "output"
WORK = HERE / "my_work"


def my_copy(template: str, target: str) -> Path | None:
    """Return my_work/<target>. If it does not exist yet, copy the template there and tell the student to fill it in."""
    WORK.mkdir(exist_ok=True)
    dst = WORK / target
    if not dst.exists():
        shutil.copy(HERE / "templates" / template, dst)
        print(f"\nCreated my_work/{target} from the template.")
        print(f"Open it, fill it in, save it, and run this command again.\n")
        return None
    return dst


def read_csv(path: Path) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [{(k or "").strip(): (v or "").strip() for k, v in r.items()} for r in csv.DictReader(f)]


def write(name: str, text: str) -> None:
    OUT.mkdir(exist_ok=True)
    (OUT / name).write_text(text, encoding="utf-8")
    print(f"\nWritten: output/{name}")
