#!/usr/bin/env python3
import argparse
from datetime import datetime
from pathlib import Path
import stat


SKILL_ROOTS = (
    ("skills", ".agents/skills"),
    ("claude/skills", ".claude/skills"),
    ("antigravity/skills", ".gemini/config/skills"),
)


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


def install_skill(source, target, alias_target, backup, adopt, dry_run):
    valid_targets = {source.resolve(), alias_target.resolve()}
    if target.is_symlink() and target.resolve() in valid_targets:
        return "unchanged"
    if not target.exists() and not target.is_symlink():
        if not dry_run:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.symlink_to(source, target_is_directory=True)
        return "linked"
    if target.is_symlink() or not target.is_dir():
        return "conflict"
    if skill_contents(source) != skill_contents(target):
        return "conflict"
    if not adopt:
        return "identical copy"
    if not dry_run:
        backup.parent.mkdir(parents=True, exist_ok=True)
        target.rename(backup)
        try:
            target.symlink_to(source, target_is_directory=True)
        except OSError:
            backup.rename(target)
            raise
    return "adopted"


def install(repo, home, adopt, dry_run):
    prefix = "would " if dry_run else ""
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup_root = home / ".dotagents-backups" / stamp
    conflicts = 0
    for source_root, target_root in SKILL_ROOTS:
        for source in sorted((repo / source_root).iterdir()):
            if not (source / "SKILL.md").is_file():
                continue
            relative = Path(target_root) / source.name
            target = home / relative
            alias_target = home / ".agents/skills" / source.name if source.is_symlink() else source
            status = install_skill(source, target, alias_target, backup_root / relative, adopt, dry_run)
            if status == "unchanged":
                continue
            if status == "conflict":
                conflicts += 1
            if status == "adopted":
                print(f"{prefix}{status}: {target} (backup: {backup_root / relative})")
            else:
                print(f"{prefix if status == 'linked' else ''}{status}: {target}")
    return 1 if conflicts else 0


def main():
    parser = argparse.ArgumentParser(description="Link dotagents skills into user skill directories.")
    parser.add_argument("--dry-run", action="store_true", help="Show changes without writing files.")
    parser.add_argument("--adopt", action="store_true", help="Back up identical copies and replace them with links.")
    args = parser.parse_args()
    repo = Path(__file__).resolve().parent
    return install(repo, Path.home(), args.adopt, args.dry_run)


if __name__ == "__main__":
    raise SystemExit(main())
