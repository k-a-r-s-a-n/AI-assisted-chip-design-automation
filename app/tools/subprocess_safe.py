"""Safe subprocess execution: argument lists only, no shell=True, timeouts."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import time
from dataclasses import dataclass

DEFAULT_TIMEOUT = 15
SAFE_FILENAME_RE = re.compile(r"^[A-Za-z0-9_.\-]+$")


class UnsafeFilenameError(Exception):
    pass


class MissingToolError(Exception):
    def __init__(self, tool: str):
        super().__init__(
            f"Required tool '{tool}' was not found on PATH. Install it or "
            f"continue with the documented fallback policy."
        )
        self.tool = tool


@dataclass
class SafeRunResult:
    command: list
    returncode: int
    stdout: str
    stderr: str
    cwd: str
    timed_out: bool = False
    duration_seconds: float = 0.0


def sanitize_filename(name: str) -> str:
    base = os.path.basename(name)
    if base != name or not SAFE_FILENAME_RE.match(base):
        raise UnsafeFilenameError(f"Unsafe filename rejected: {name!r}")
    return base


def tool_available(executable: str) -> bool:
    return shutil.which(executable) is not None


def require_tool(executable: str) -> None:
    if not tool_available(executable):
        raise MissingToolError(executable)


def run_safe(args: list, cwd: str, timeout: int = DEFAULT_TIMEOUT) -> SafeRunResult:
    if not args:
        raise ValueError("args must be a non-empty list")

    start = time.time()
    try:
        proc = subprocess.run(
            args, cwd=cwd, capture_output=True, timeout=timeout,
            check=False, shell=False, text=True,
        )
        return SafeRunResult(
            command=args, returncode=proc.returncode,
            stdout=proc.stdout, stderr=proc.stderr, cwd=cwd,
            timed_out=False, duration_seconds=time.time() - start,
        )
    except subprocess.TimeoutExpired as e:
        stdout = e.stdout.decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
        stderr = e.stderr.decode() if isinstance(e.stderr, bytes) else (e.stderr or "")
        return SafeRunResult(
            command=args, returncode=-1, stdout=stdout,
            stderr=stderr + f"\n[TIMEOUT after {timeout}s]",
            cwd=cwd, timed_out=True, duration_seconds=timeout,
        )