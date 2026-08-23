"""Verilator lint-only driver with strict Verilog-2001 settings."""
from __future__ import annotations

from dataclasses import dataclass, field

from app.tools.subprocess_safe import run_safe, tool_available

SUPPRESSED_WARNINGS = ["-Wno-UNOPTFLAT", "-Wno-EOFNEWLINE", "-Wno-DECLFILENAME"]

SERIOUS_WARNING_MARKERS = [
    "MULTIDRIVEN", "WIDTH", "UNDRIVEN", "LATCH", "COMBDLY",
    "PINMISSING", "PINCONNECTEMPTY", "%Error",
]


@dataclass
class LintResult:
    tool_available: bool
    passed: bool
    warnings: list = field(default_factory=list)
    errors: list = field(default_factory=list)
    raw_stdout: str = ""
    raw_stderr: str = ""
    command: list = field(default_factory=list)
    fallback_used: bool = False


def run_lint(verilog_path: str, cwd: str, timeout: int = 15) -> LintResult:
    if not tool_available("verilator"):
        return LintResult(
            tool_available=False, passed=False, fallback_used=True,
            errors=["Verilator not installed. Continuing requires explicit "
                    "user confirmation (fallback policy)."],
        )

    args = [
        "verilator", "--lint-only", "-Wall",
        "+1364-1995ext+v", *SUPPRESSED_WARNINGS, verilog_path,
    ]
    result = run_safe(args, cwd=cwd, timeout=timeout)
    combined = result.stdout + "\n" + result.stderr

    errors = [line for line in combined.splitlines() if "%Error" in line]
    warnings = [line for line in combined.splitlines() if "%Warning" in line]
    serious = [w for w in warnings
               if any(marker in w for marker in SERIOUS_WARNING_MARKERS)]

    passed = result.returncode == 0 and not errors and not serious

    return LintResult(
        tool_available=True, passed=passed,
        warnings=warnings, errors=errors + serious,
        raw_stdout=result.stdout, raw_stderr=result.stderr,
        command=args,
    )