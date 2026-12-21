"""Quét Markdown mà không ghi nội dung nhạy cảm vào log."""

import re
import sys
from pathlib import Path

RULES = {
    "email": re.compile(r"[\w.+%'-]+@[\w-]+(?:\.[\w-]+)+", re.I),
    "windows": re.compile(r"(?<!\w)[a-z]:[\\/]|[\\/]users[\\/]|\\\\[\w.-]+\\", re.I),
    "token": re.compile(
        r"(?:github_pat_|gh[pousr]_|sk-|xox[baprs]-|AIza|AKIA)[\w-]{12,}"
        r"|(?:api[_-]?key|access[_-]?token|token|secret|key)['\"]?\s*[:=]\s*['\"]?[\w./+=-]{8,}"
        r"|\bbearer\s+[\w./+=-]{8,}"
        r"|\beyJ[\w-]+\.[\w-]+\.[\w-]+",
        re.I,
    ),
}


def main():
    failed = False
    for path in sorted(Path(".").rglob("*")):
        if ".git" in path.parts or path.suffix.lower() != ".md":
            continue
        if path.is_symlink():
            print("Không chấp nhận liên kết tượng trưng Markdown.")
            return 2
        if not path.is_file():
            continue
        with path.open(encoding="utf-8") as source:
            for number, line in enumerate(source, 1):
                for label, pattern in RULES.items():
                    if pattern.search(line):
                        print(f"{path.as_posix()}:{number} [{label}]")
                        failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
