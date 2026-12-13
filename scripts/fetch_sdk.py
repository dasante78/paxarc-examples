"""Install the exact source revision from requirements.txt for npm's local dependency."""

import re
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
source = "https://github.com/dasante78/paxarc.git"
match = re.search(
    re.escape(source) + r"@([0-9a-f]{40})$",
    (root / "requirements.txt").read_text(),
    re.MULTILINE,
)
if not match:
    sys.exit("Expected a full GitHub revision in requirements.txt.")
revision = match[1]
folder = root / ".vendor" / "paxarc"


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


if not folder.exists():
    folder.parent.mkdir(exist_ok=True)
    git("clone", "--no-checkout", "--quiet", source, str(folder))
    git("-C", str(folder), "checkout", "--detach", "--quiet", revision)
if (
    not (folder / ".git").is_dir()
    or git("-C", str(folder), "rev-parse", "HEAD") != revision
):
    sys.exit(
        "The SDK checkout differs from the expected revision. Move .vendor/paxarc aside and retry."
    )
if git("-C", str(folder), "status", "--porcelain"):
    sys.exit("The SDK checkout has local edits. Move .vendor/paxarc aside and retry.")
print(f"Node SDK ready at {revision[:12]}")
