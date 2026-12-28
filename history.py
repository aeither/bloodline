"""Extract first-parent git history as raw+numstat log bytes."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

_GIT_ENV_DROP = (
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_COMMON_DIR",
    "GIT_INDEX_FILE",
    "GIT_OBJECT_DIRECTORY",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_NAMESPACE",
    "GIT_CEILING_DIRECTORIES",
    "GIT_DISCOVERY_ACROSS_FILESYSTEM",
    "GIT_CONFIG",
    "GIT_CONFIG_GLOBAL",
    "GIT_CONFIG_SYSTEM",
    "GIT_CONFIG_COUNT",
    "GIT_CONFIG_PARAMETERS",
    "GIT_PROXY_COMMAND",
    "GIT_SSH",
    "GIT_SSH_COMMAND",
    "GIT_ASKPASS",
    "SSH_ASKPASS",
    "GIT_EXEC_PATH",
)

_LOG_ARGS = (
    "log",
    "--reverse",
    "--first-parent",
    "--raw",
    "--numstat",
    "--format=@%cs",
    "--no-renames",
    "--no-color",
    "--no-ext-diff",
    "--no-textconv",
    "--no-show-signature",
    "HEAD",
)


class HistoryError(Exception):
    """Raised when a local repository cannot be extracted."""


def extract(repo) -> bytes:
    """Return git log bytes for a local repository.

    Runs:
        git log --reverse --first-parent --raw --numstat --format=@%cs --no-renames HEAD
    with core.quotePath=true. Does not use the network. Empty and shallow
    repositories raise HistoryError.
    """
    path = _local_repo_path(repo)
    env = _git_env()
    _ensure_usable_repo(path, env)
    result = _git(path, env, *_LOG_ARGS)
    if result.returncode != 0:
        raise HistoryError(_git_message(result, "git log failed"))
    return result.stdout


def _local_repo_path(repo) -> Path:
    if repo is None:
        raise HistoryError("repository path is required")
    try:
        raw = os.fspath(repo)
    except TypeError as exc:
        raise HistoryError("repository path is required") from exc
    if isinstance(raw, bytes):
        raw = os.fsdecode(raw)
    text = str(raw).strip()
    if not text:
        raise HistoryError("repository path is required")
    lowered = text.lower()
    if "://" in text or lowered.startswith(("git@", "ssh:")):
        raise HistoryError("local git repos only")
    path = Path(text).expanduser()
    try:
        path = path.resolve()
    except OSError as exc:
        raise HistoryError("repository path is not usable") from exc
    if not path.exists():
        raise HistoryError("repository path does not exist")
    return path


def _git_env() -> dict:
    env = os.environ.copy()
    for key in list(env):
        if key.startswith(("GIT_CONFIG_KEY_", "GIT_CONFIG_VALUE_")):
            env.pop(key, None)
    for key in _GIT_ENV_DROP:
        env.pop(key, None)
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    env["GIT_CONFIG_GLOBAL"] = os.devnull
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GIT_ASKPASS"] = "true"
    env["SSH_ASKPASS"] = "true"
    env["GIT_OPTIONAL_LOCKS"] = "0"
    env["GIT_NO_LAZY_FETCH"] = "1"
    env["GIT_PAGER"] = "cat"
    env["PAGER"] = "cat"
    env["LC_ALL"] = "C"
    env["LANG"] = "C"
    return env


def _git_prefix(path: Path) -> list:
    return [
        "git",
        "-C",
        str(path),
        "--no-pager",
        "--no-optional-locks",
        "--no-lazy-fetch",
        "-c",
        "core.quotePath=true",
        "-c",
        "core.pager=cat",
        "-c",
        "color.ui=false",
        "-c",
        "color.diff=false",
        "-c",
        "color.status=false",
        "-c",
        "log.showSignature=false",
    ]


def _git(path: Path, env: dict, *args: str) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(
            _git_prefix(path) + list(args),
            capture_output=True,
            env=env,
            check=False,
        )
    except OSError as exc:
        raise HistoryError("git is not available") from exc


def _git_text(path: Path, env: dict, *args: str) -> str:
    result = _git(path, env, *args)
    if result.returncode != 0:
        raise HistoryError(_git_message(result, "git command failed"))
    return result.stdout.decode("utf-8", "replace").strip()


def _ensure_usable_repo(path: Path, env: dict) -> None:
    probe = _git(
        path, env, "rev-parse", "--is-inside-work-tree", "--is-bare-repository"
    )
    if probe.returncode != 0:
        # Bare repos and git dirs still answer --git-dir.
        git_dir = _git(path, env, "rev-parse", "--git-dir")
        if git_dir.returncode != 0:
            raise HistoryError("not a local git repository")
    head = _git(path, env, "rev-parse", "--verify", "--quiet", "HEAD")
    if head.returncode != 0:
        raise HistoryError("empty repository")
    shallow = _git_text(path, env, "rev-parse", "--is-shallow-repository")
    if shallow == "true":
        raise HistoryError("shallow repository")


def _git_message(result: subprocess.CompletedProcess, fallback: str) -> str:
    err = result.stderr.decode("utf-8", "replace").strip()
    return err or fallback
