from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from install import install, SKILL_ROOTS


class InstallTests(unittest.TestCase):
    def setUp(self):
        root = TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.repo = Path(root.name) / "repo"
        self.home = Path(root.name) / "home"
        for source, target in SKILL_ROOTS:
            (self.repo / source).mkdir(parents=True)
            (self.home / target).mkdir(parents=True)
        self.shared = self.home / ".agents/skills"
        self.claude = self.home / ".claude/skills"
        self.backups = self.home / ".dotagents-backups"

    def run_install(self, dry_run=False):
        output = StringIO()
        with redirect_stdout(output):
            self.assertEqual(install(self.repo, self.home, False, dry_run), 0)
        return output.getvalue()

    def test_upgrade(self):
        links = {
            self.shared / "focused-debug": self.repo / "skills/focused-debug",
            self.claude / "focused-debug": Path("../../.agents/skills/focused-debug"),
            self.claude / "ja-humanizer": self.repo / "claude/skills/ja-humanizer",
            self.claude / "m01-ownership": self.repo / "skills/m01-ownership",
            self.shared / "astra-ui": self.repo / "skills/astra-ui",
        }
        for link, dest in links.items():
            link.symlink_to(dest)
        self.assertEqual(self.run_install(dry_run=True).count("would retire:"), len(links))
        self.assertFalse(self.backups.exists())
        for link in links:
            self.assertTrue(link.is_symlink())
        self.assertEqual(self.run_install().count("retire:"), len(links))
        backup, = self.backups.iterdir()
        for link, dest in links.items():
            self.assertFalse(link.is_symlink())
            self.assertEqual((backup / link.relative_to(self.home)).readlink(), dest)
        self.assertEqual(self.run_install(), "")

    def test_preserve_unmanaged_entries(self):
        (self.shared / "focused-debug").symlink_to("/other/skills/focused-debug")
        (self.claude / "focused-debug").symlink_to("../../.agents/skills/focused-debug")
        (self.shared / "astra-ui").mkdir()
        (self.shared / "personal").symlink_to(self.repo / "skills/personal")
        (self.claude / "ja-humanizer").symlink_to("../../.agents/skills/ja-humanizer")
        self.assertEqual(self.run_install(), "")
        self.assertFalse(self.backups.exists())
        self.assertTrue((self.shared / "astra-ui").is_dir())
        self.assertTrue((self.claude / "focused-debug").is_symlink())

    def test_conflict_keeps_old_link_until_replacement_can_be_installed(self):
        old = self.shared / "astra-ui"
        old.symlink_to(self.repo / "skills/astra-ui")
        new = self.repo / "skills/ui-verification"
        new.mkdir()
        (new / "SKILL.md").write_text("new")
        target = self.shared / new.name
        target.write_text("local")
        with redirect_stdout(StringIO()):
            self.assertEqual(install(self.repo, self.home, False, False), 1)
        self.assertTrue(old.is_symlink())
        self.assertEqual(target.read_text(), "local")
        self.assertFalse(self.backups.exists())
        target.unlink()
        self.run_install()
        self.assertFalse(old.is_symlink())
        self.assertEqual(target.resolve(), new)
