#!/usr/bin/env python3
import argparse
from datetime import datetime
import os
from pathlib import Path
import stat


SKILL_ROOTS = (
    ("skills", ".agents/skills"),
    ("claude/skills", ".claude/skills"),
    ("antigravity/skills", ".gemini/config/skills"),
)

RETIRED_SHARED = (
    "coordinate-agents", "focused-debug", "ja-humanizer", "manage-agent-pair",
    "semantic-code-search", "m01-ownership", "m02-resource", "m03-mutability",
    "m14-mental-model", "m15-anti-pattern",
)
RETIRED_CODEX = (
    "astra-task-brief", "astra-verify-done", "astra-ui", "astra-motion",
    "astra-spec-first", "astra-subagents", "astra-evals",
)


def points_to(link, destination):
    return link.is_symlink() and Path(os.path.abspath(link.parent / link.readlink())) == destination


def retire_links(repo, home, backup_root, dry_run):
    def retire(link):
        backup = backup_root / link.relative_to(home)
        if not dry_run:
            backup.parent.mkdir(parents=True, exist_ok=True)
            link.rename(backup)
        print(f"{'would ' if dry_run else ''}retire: {link} (backup: {backup})")

    for name in RETIRED_SHARED + RETIRED_CODEX:
        source = repo / "skills" / name
        if source.exists():
            continue
        shared = home / ".agents/skills" / name
        managed = points_to(shared, source)
        if name in RETIRED_SHARED:
            claude = home / ".claude/skills" / name
            old_source = repo / "claude/skills" / name
            if not old_source.exists() and (
                points_to(claude, old_source)
                or points_to(claude, source)
                or (managed and points_to(claude, shared))
            ):
                retire(claude)
        if managed:
            retire(shared)


def skill_contents(directory):
    contents = {}
    for path in directory.rglob("*"):
        relative = path.relative_to(directory)
        if "__pycache__" in relative.parts or path.suffix == ".pyc":
            continue
        if path.is_symlink():
            contents[relative] = ("link", path.readlink())
        elif path.is_file():
            executable = bool(path.stat().st_mode & stat.S_IXUSR)
            contents[relative] = ("file", executable, path.read_bytes())
    return contents


def same_contents(source, target):
    if source.is_dir() and target.is_dir():
        return skill_contents(source) == skill_contents(target)
    return source.is_file() and target.is_file() and source.read_bytes() == target.read_bytes()


def install_link(source, target, backup, adopt, dry_run, *, link_source=None, alias_target=None):
    link_source = link_source or source
    valid_targets = {source.resolve(), link_source.resolve()}
    if alias_target is not None:
        valid_targets.add(alias_target.resolve())
    if target.is_symlink() and target.resolve() in valid_targets:
        return "unchanged"
    if not target.exists() and not target.is_symlink():
        if not dry_run:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.symlink_to(link_source, target_is_directory=source.is_dir())
        return "linked"
    if target.is_symlink() or not same_contents(source, target):
        return "conflict"
    if not adopt:
        return "identical copy"
    if not dry_run:
        backup.parent.mkdir(parents=True, exist_ok=True)
        target.rename(backup)
        try:
            target.symlink_to(link_source, target_is_directory=source.is_dir())
        except OSError:
            backup.rename(target)
            raise
    return "adopted"


def report(status, source, target, backup, dry_run):
    if status == "unchanged":
        return
    prefix = "would " if dry_run else ""
    if status == "adopted":
        print(f"{prefix}{status}: {target} (backup: {backup})")
    elif status == "linked":
        print(f"{prefix}{status}: {target}")
    elif status == "conflict":
        print(f"{status}: {target} (compare with {source})")
    else:
        print(f"{status}: {target}")


def install_instructions(repo, home, backup_root, adopt, dry_run):
    shared_file = Path(".agents/AGENTS.md")
    shared_link = home / shared_file
    entries = (
        ("codex", Path(".codex/AGENTS.md"), None),
        ("shared", shared_file, None),
        ("shared", Path(".claude/CLAUDE.md"), shared_link),
        ("shared", Path(".gemini/config/AGENTS.md"), shared_link),
    )
    conflicts = 0
    shared_ready = False
    for variant, relative, link_source in entries:
        if link_source is not None and not shared_ready:
            continue
        source = repo / "instructions" / variant / "AGENTS.md"
        target = home / relative
        backup = backup_root / relative
        status = install_link(source, target, backup, adopt, dry_run, link_source=link_source)
        report(status, source, target, backup, dry_run)
        if status == "conflict":
            conflicts += 1
        if relative == shared_file:
            shared_ready = status in ("unchanged", "linked", "adopted")
    return conflicts


def install(repo, home, adopt, dry_run, instructions=False):
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup_root = home / ".dotagents-backups" / stamp
    conflicts = 0
    for source_root, target_root in SKILL_ROOTS:
        for source in sorted((repo / source_root).iterdir()):
            if not (source / "SKILL.md").is_file():
                continue
            relative = Path(target_root) / source.name
            target = home / relative
            backup = backup_root / relative
            alias_target = home / ".agents/skills" / source.name if source.is_symlink() else None
            status = install_link(source, target, backup, adopt, dry_run, alias_target=alias_target)
            report(status, source, target, backup, dry_run)
            if status == "conflict":
                conflicts += 1
    if instructions:
        conflicts += install_instructions(repo, home, backup_root, adopt, dry_run)
    if not conflicts:
        retire_links(repo, home, backup_root, dry_run)
    return 1 if conflicts else 0


def main():
    parser = argparse.ArgumentParser(description="Link dotagents skills into user skill directories.")
    parser.add_argument("--dry-run", action="store_true", help="Show changes without writing files.")
    parser.add_argument("--adopt", action="store_true", help="Back up identical copies and replace them with links.")
    parser.add_argument("--instructions", action="store_true", help="Also link the personal instruction files.")
    args = parser.parse_args()
    repo = Path(__file__).resolve().parent
    return install(repo, Path.home(), args.adopt, args.dry_run, args.instructions)


if __name__ == "__main__":
    raise SystemExit(main())
