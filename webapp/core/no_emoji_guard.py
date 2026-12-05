"""
Strict No-Emoji Policy Guard for GP2 Web Application
====================================================
Enforces the project creation rule: NO Unicode emojis, pictographs, dingbats,
or emoji variation selectors are permitted anywhere in the website codebase
(HTML, CSS, JS, Python backend, API responses, or generated PDF templates).
"""

import os
import re

# Comprehensive regex covering all Unicode emoji blocks, dingbats, pictographs,
# variation selector-16 (FE0F), combining enclosing keycap (20E3), and arrow emojis.
EMOJI_PATTERN = re.compile(
    "["
    "\U0001F1E0-\U0001F1FF"  # Regional indicator flags
    "\U0001F300-\U0001F5FF"  # Misc Symbols & Pictographs
    "\U0001F600-\U0001F64F"  # Emoticons
    "\U0001F680-\U0001F6FF"  # Transport & Map Symbols
    "\U0001F700-\U0001F77F"  # Alchemical Symbols
    "\U0001F780-\U0001F7FF"  # Geometric Shapes Extended
    "\U0001F800-\U0001F8FF"  # Supplemental Arrows-C
    "\U0001F900-\U0001F9FF"  # Supplemental Symbols & Pictographs
    "\U0001FA00-\U0001FA6F"  # Chess Symbols
    "\U0001FA70-\U0001FAFF"  # Symbols & Pictographs Extended-A
    "\U00002600-\U000026FF"  # Misc Symbols
    "\U00002700-\U000027BF"  # Dingbats
    "\U00002300-\U000023FF"  # Misc Technical (watch, hourglass, play, etc.)
    "\U00002B00-\U00002BFF"  # Misc Symbols & Arrows (stars, arrows)
    "\U0000FE0F"             # Emoji Variation Selector-16
    "\U000020E3"             # Combining Enclosing Keycap
    "]+"
)

SCAN_EXTENSIONS = (".html", ".js", ".css", ".py")
IGNORE_FILES = {"no_emoji_guard.py"}


def scan_webapp_for_emojis(webapp_dir: str) -> list[dict]:
    """Scans all frontend and backend files in `webapp_dir` for disallowed emojis."""
    violations = []
    for dirpath, _, filenames in os.walk(webapp_dir):
        if "__pycache__" in dirpath:
            continue
        for fn in sorted(filenames):
            if not fn.endswith(SCAN_EXTENSIONS) or fn in IGNORE_FILES:
                continue
            full_path = os.path.join(dirpath, fn)
            rel_path = os.path.relpath(full_path, webapp_dir)
            with open(full_path, "r", encoding="utf-8") as f:
                for line_no, line in enumerate(f, 1):
                    found = EMOJI_PATTERN.findall(line)
                    if found:
                        violations.append(
                            {
                                "file": rel_path,
                                "line": line_no,
                                "matches": found,
                                "snippet": line.strip()[:100],
                            }
                        )
    return violations


def enforce_no_emojis(webapp_dir: str) -> None:
    """Raises RuntimeError if ANY emoji is present in the website codebase."""
    violations = scan_webapp_for_emojis(webapp_dir)
    if violations:
        details = "\n".join(
            f"  - {v['file']}:{v['line']} -> {v['matches']} | {v['snippet']}"
            for v in violations
        )
        raise RuntimeError(
            f"NO-EMOJI POLICY VIOLATION: Found {len(violations)} emoji occurrence(s) in webapp:\n{details}"
        )


if __name__ == "__main__":
    import sys

    sys.stdout.reconfigure(encoding="utf-8")
    webapp_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    enforce_no_emojis(webapp_root)
    print("PASS: Zero emojis found across all webapp files (HTML, CSS, JS, Python).")
