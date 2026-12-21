from __future__ import annotations

from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[1]
TARGETS = [
    ROOT / "src/dealwatcher/api",
    ROOT / "src/dealwatcher/application",
    ROOT / "src/dealwatcher/worker",
    ROOT / "src/dealwatcher/persistence",
    ROOT / "scripts/product_smoke.py",
    ROOT / "scripts/smoke_product.sh",
]
PATTERNS = [
    re.compile(r"\bfrom\s+dealwatcher\.legacy\.db_repo\s+import\b"),
    re.compile(r"\bDatabaseRepository\b"),
    re.compile(r"\blegacy-import\b"),
    re.compile(r"\blegacy-maintenance\b"),
]


def iter_files(target: Path) -> list[Path]:
    if target.is_file():
        return [target]
    return sorted(path for path in target.rglob("*") if path.is_file() and path.suffix in {".py", ".sh"})


def main() -> int:
    failures: list[str] = []
    scanned = 0
    for target in TARGETS:
        if not target.exists():
            failures.append(f"{target.relative_to(ROOT)}: declared target does not exist")
            continue
        files = iter_files(target)
        if not files:
            failures.append(f"{target.relative_to(ROOT)}: target matched 0 scannable files")
            continue
        for path in files:
            scanned += 1
            text = path.read_text(encoding="utf-8")
            for lineno, line in enumerate(text.splitlines(), start=1):
                for pattern in PATTERNS:
                    if pattern.search(line):
                        rel = path.relative_to(ROOT)
                        failures.append(f"{rel}:{lineno}: live runtime path references legacy bridge: {line.strip()}")

    if scanned == 0:
        failures.append("scanned 0 files across all targets")

    if failures:
        print("live runtime legacy bridge check failed:", file=sys.stderr)
        for item in failures:
            print(item, file=sys.stderr)
        return 1

    print(f"no live runtime legacy bridge references found ({scanned} files scanned)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
