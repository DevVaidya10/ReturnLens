"""Check the Git index before publishing. No application dependencies required."""

import json
import re
import subprocess


def git(*args):
    return subprocess.check_output(["git", *args])


allowed = re.compile(
    r"(?:\.dockerignore|\.gitignore|\.env\.example|Dockerfile|README\.md|LICENSE|"
    r"\.github/workflows/public\.yml|(?:setup|start)\.ps1|"
    r"backend/requirements(?:-public|-demo)?\.txt|(?:backend/app/(?:services/)?|ml/|tests/|scripts/)\w+\.py|"
    r"docs/(?:[\w-]+\.md|ReturnLens-template\.csv)|notebooks/\w+\.ipynb|"
    r"frontend/(?:(?:index|calculator)\.html|(?:package(?:-lock)?|tsconfig)\.json|"
    r"vite\.config\.ts|src/[\w.]+\.(?:tsx?|css)|tests/[\w.]+\.(?:ts|mjs)))"
)
sensitive = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----|(?:ghp_|github_pat_|AKIA|sk-)[\w-]{16,}|"
    r"https?://[^/\s]+:[^/\s]+@|(?:password|secret|token|api[_-]?key)[\x22']?\s*[:=]\s*[\x22'][^\s\x22']{6,}|"
    r"data:image/\w+;base64,|^\d+;\d{4}-\d\d-\d\d;|[\w.%+-]+@[\w.-]+\.[a-z]{2,}",
    re.IGNORECASE | re.MULTILINE,
)
entries = git("ls-files", "--stage", "-z").decode().strip("\0").split("\0")
if not entries[0]:
    raise SystemExit("Empty index. Stage the reviewed source files first.")
errors = []
for entry in entries:
    info, path = entry.split("\t", 1)
    mode, oid, stage = info.split()
    if mode not in {"100644", "100755"} or stage != "0" or not allowed.fullmatch(path):
        errors.append(path)
        continue
    raw = git("cat-file", "blob", oid)
    content = raw.decode("utf-8-sig")
    if len(raw) > 500000 or "\0" in content or sensitive.search(content):
        errors.append(path)
    if path.endswith(".csv") and content.splitlines() != [
        "orderID,articleID,sizeCode,colorCode,category,payment,price,rrp,voucher,season,prior,avgSpend,recency,tenure,popularity"
    ]:
        errors.append(path)
    if path.endswith(".ipynb"):
        nb = json.loads(content)
        if nb["metadata"].get("widgets") or any(
            c.get("outputs")
            or c.get("attachments")
            or c.get("execution_count") is not None
            for c in nb["cells"]
        ):
            errors.append(path)
if errors:
    raise SystemExit("Review blocked files: " + ", ".join(errors))
print(f"Checked {len(entries)} Git index files")
