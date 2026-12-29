"""Checks that every apt package the playbook asks for still exists in Kali.

Used by .github/workflows/try-on-kali.yml, after apt-get update.
"""

import glob
import subprocess
import sys

import yaml

wanted = {}


def note(names, where):
    for name in [names] if isinstance(names, str) else names or []:
        if "{{" not in name:
            wanted.setdefault(name, set()).add(where)


def walk(tasks, where):
    for task in tasks or []:
        apt = task.get("ansible.builtin.apt")
        if isinstance(apt, dict):
            note(apt.get("name"), where)
        walk(task.get("block"), where)


for path in glob.glob("roles/*/tasks/*.yml"):
    with open(path, encoding="utf-8") as file:
        walk(yaml.safe_load(file), path)
with open("roles/dotfiles/vars/main.yml", encoding="utf-8") as file:
    note(yaml.safe_load(file)["apt_packages"], "roles/dotfiles/vars/main.yml")

ELSEWHERE = {"code", "sublime-text"}  # these come from the makers' own repositories
missing = []
for name in sorted(set(wanted) - ELSEWHERE):
    out = subprocess.run(["apt-cache", "policy", name], capture_output=True, text=True, check=True).stdout
    if "Candidate:" not in out or "Candidate: (none)" in out:
        missing.append(name)
        near = subprocess.run(["apt-cache", "search", "--names-only", name.split("-")[0]], capture_output=True, text=True, check=True).stdout
        print("  close names: " + ", ".join(line.split(" - ")[0] for line in near.splitlines()[:40]))
        print(f"MISSING {name}: {', '.join(sorted(wanted[name]))}")
print(f"{len(wanted)} packages checked, {len(missing)} missing")
sys.exit(1 if missing else 0)
