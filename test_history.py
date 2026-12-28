"""Tests for history.extract."""

from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from history import HistoryError, extract


def _git(repo: Path, *args: str, check: bool = True, env=None, extra_config=None):
    cmd = ["git", "-C", str(repo)]
    if extra_config:
        for key, value in extra_config:
            cmd.extend(["-c", f"{key}={value}"])
    cmd.extend(args)
    merged = os.environ.copy()
    if env:
        merged.update(env)
    return subprocess.run(
        cmd,
        capture_output=True,
        check=check,
        env=merged,
    )


def _init_repo(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    _git(path, "init", "-b", "main")
    _git(path, "config", "user.email", "test@example.com")
    _git(path, "config", "user.name", "Test")
    _git(path, "config", "commit.gpgsign", "false")
    return path


def _commit(repo: Path, message: str, date: str) -> None:
    stamp = f"{date}T12:00:00"
    env = {
        "GIT_AUTHOR_DATE": stamp,
        "GIT_COMMITTER_DATE": stamp,
    }
    _git(repo, "add", "-A")
    _git(repo, "commit", "-m", message, env=env)


def _canonical_log(repo: Path) -> bytes:
    result = _git(
        repo,
        "-c",
        "core.quotePath=true",
        "log",
        "--reverse",
        "--first-parent",
        "--raw",
        "--numstat",
        "--format=@%cs",
        "--no-renames",
        "HEAD",
        extra_config=[
            ("color.ui", "false"),
            ("log.showSignature", "false"),
        ],
    )
    return result.stdout


class ExtractHistoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_returns_canonical_log_bytes(self) -> None:
        repo = _init_repo(self.root / "repo")
        (repo / "readme.txt").write_text("hello\n", encoding="utf-8")
        _commit(repo, "add readme", "2026-01-01")
        (repo / "readme.txt").write_text("hello\nworld\n", encoding="utf-8")
        _commit(repo, "edit readme", "2026-01-02")

        data = extract(repo)
        self.assertIsInstance(data, bytes)
        self.assertEqual(data, _canonical_log(repo))
        text = data.decode("utf-8")
        self.assertTrue(text.startswith("@2026-01-01\n"))
        self.assertIn("@2026-01-02\n", text)
        self.assertLess(text.index("@2026-01-01"), text.index("@2026-01-02"))
        self.assertIn("A\treadme.txt", text)
        self.assertIn("M\treadme.txt", text)

    def test_merge_follows_first_parent_only(self) -> None:
        repo = _init_repo(self.root / "merge")
        (repo / "main.txt").write_text("main\n", encoding="utf-8")
        _commit(repo, "main root", "2026-02-01")

        _git(repo, "checkout", "-b", "feat")
        (repo / "feat.txt").write_text("feat\n", encoding="utf-8")
        _commit(repo, "feature work", "2026-02-02")

        _git(repo, "checkout", "main")
        (repo / "main.txt").write_text("main\nmore\n", encoding="utf-8")
        _commit(repo, "main work", "2026-02-03")

        stamp = "2026-02-04T12:00:00"
        _git(
            repo,
            "merge",
            "--no-ff",
            "feat",
            "-m",
            "merge feat",
            env={"GIT_AUTHOR_DATE": stamp, "GIT_COMMITTER_DATE": stamp},
        )

        data = extract(repo)
        self.assertEqual(data, _canonical_log(repo))
        text = data.decode("utf-8")
        self.assertIn("@2026-02-01\n", text)
        self.assertIn("@2026-02-03\n", text)
        self.assertIn("@2026-02-04\n", text)
        self.assertNotIn("@2026-02-02\n", text)
        merge_section = text.split("@2026-02-04\n", 1)[1]
        self.assertIn("A\tfeat.txt", merge_section)
        self.assertIn("1\t0\tfeat.txt", merge_section)
        self.assertNotIn("feature work", text)

    def test_deletion_is_recorded(self) -> None:
        repo = _init_repo(self.root / "delete")
        (repo / "keep.txt").write_text("keep\n", encoding="utf-8")
        (repo / "gone.txt").write_text("gone\nline\n", encoding="utf-8")
        _commit(repo, "add files", "2026-03-01")
        (repo / "gone.txt").unlink()
        _commit(repo, "delete gone", "2026-03-02")

        data = extract(repo)
        self.assertEqual(data, _canonical_log(repo))
        text = data.decode("utf-8")
        delete_section = text.split("@2026-03-02\n", 1)[1]
        self.assertIn("D\tgone.txt", delete_section)
        self.assertIn("0\t2\tgone.txt", delete_section)
        self.assertNotIn("D\tkeep.txt", delete_section)

    def test_quote_path_overrides_repo_config(self) -> None:
        repo = _init_repo(self.root / "quote")
        _git(repo, "config", "core.quotePath", "false")
        _git(repo, "config", "color.ui", "always")
        name = "caf\u00e9.txt"
        (repo / name).write_text("unicode\n", encoding="utf-8")
        _commit(repo, "unicode path", "2026-04-01")

        data = extract(repo)
        text = data.decode("utf-8")
        self.assertIn(r'"caf\303\251.txt"', text)
        self.assertNotIn(name, text)
        self.assertNotIn("\x1b[", text)

    def test_empty_repository_errors(self) -> None:
        repo = _init_repo(self.root / "empty")
        with self.assertRaises(HistoryError) as ctx:
            extract(repo)
        self.assertIn("empty", str(ctx.exception).lower())

    def test_shallow_repository_errors(self) -> None:
        source = _init_repo(self.root / "source")
        (source / "a.txt").write_text("a\n", encoding="utf-8")
        _commit(source, "one", "2026-05-01")
        (source / "b.txt").write_text("b\n", encoding="utf-8")
        _commit(source, "two", "2026-05-02")

        shallow = self.root / "shallow"
        subprocess.run(
            ["git", "clone", "--depth", "1", source.as_uri(), str(shallow)],
            capture_output=True,
            check=True,
        )
        with self.assertRaises(HistoryError) as ctx:
            extract(shallow)
        self.assertIn("shallow", str(ctx.exception).lower())

    def test_rejects_non_repository_and_remote_url(self) -> None:
        plain = self.root / "plain"
        plain.mkdir()
        with self.assertRaises(HistoryError):
            extract(plain)
        with self.assertRaises(HistoryError):
            extract("https://github.com/anomalyco/blood")

    def test_ignores_git_dir_environment(self) -> None:
        repo = _init_repo(self.root / "real")
        (repo / "a.txt").write_text("a\n", encoding="utf-8")
        _commit(repo, "real", "2026-06-01")

        other = _init_repo(self.root / "other")
        (other / "b.txt").write_text("b\n", encoding="utf-8")
        _commit(other, "other", "2026-06-02")

        previous = os.environ.get("GIT_DIR")
        os.environ["GIT_DIR"] = str(other / ".git")
        try:
            data = extract(repo)
        finally:
            if previous is None:
                os.environ.pop("GIT_DIR", None)
            else:
                os.environ["GIT_DIR"] = previous
        text = data.decode("utf-8")
        self.assertIn("a.txt", text)
        self.assertNotIn("b.txt", text)


if __name__ == "__main__":
    unittest.main()
