"""Icarus Verilog compilation + Cocotb simulation driver."""
from __future__ import annotations

import os
from dataclasses import dataclass, field

from app.tools.subprocess_safe import run_safe, tool_available


@dataclass
class CompileResult:
    tool_available: bool
    passed: bool
    raw_stdout: str = ""
    raw_stderr: str = ""
    command: list = field(default_factory=list)


@dataclass
class SimResult:
    passed: bool
    timed_out: bool
    raw_stdout: str = ""
    raw_stderr: str = ""
    command: list = field(default_factory=list)
    vcd_path: str | None = None
    error_category: str | None = None


def compile_design(verilog_path: str, cwd: str, out_name: str = "sim.out",
                    timeout: int = 15) -> CompileResult:
    if not tool_available("iverilog"):
        return CompileResult(tool_available=False, passed=False,
                              raw_stderr="iverilog not installed")
    args = ["iverilog", "-g1995", "-o", out_name, verilog_path]
    result = run_safe(args, cwd=cwd, timeout=timeout)
    return CompileResult(
        tool_available=True, passed=result.returncode == 0,
        raw_stdout=result.stdout, raw_stderr=result.stderr, command=args,
    )


def run_cocotb_sim(verilog_path: str, testbench_path: str, cwd: str,
                    top_module: str = "design", enable_vcd: bool = False,
                    timeout: int = 60) -> SimResult:
    if not tool_available("make"):
        return SimResult(passed=False, timed_out=False,
                          raw_stderr="make not installed",
                          error_category="missing_environment_tool")

    env_note = "WAVES=1" if enable_vcd else "WAVES=0"
    args = ["make", env_note]
    result = run_safe(args, cwd=cwd, timeout=timeout)
    combined = (result.stdout or "") + "\n" + (result.stderr or "")

    if result.timed_out:
        return SimResult(passed=False, timed_out=True,
                          raw_stdout=result.stdout, raw_stderr=result.stderr,
                          command=args, error_category="simulation_timeout")

    if "elaboration" in combined.lower() and "error" in combined.lower():
        category = "cocotb_elaboration_failure"
    elif "AssertionError" in combined or ("assert" in combined.lower()
                                            and "fail" in combined.lower()):
        category = "assertion_failure"
    else:
        category = None

    passed = ("FAIL=0" in combined) and result.returncode == 0

    vcd_path = None
    if enable_vcd:
        candidate = os.path.join(cwd, "dump.vcd")
        if os.path.exists(candidate):
            vcd_path = candidate

    return SimResult(
        passed=passed, timed_out=False,
        raw_stdout=result.stdout, raw_stderr=result.stderr,
        command=args, vcd_path=vcd_path,
        error_category=category if not passed else None,
    )


def write_cocotb_makefile(cwd: str, verilog_filename: str, test_module: str,
                           top_module: str = "design") -> str:
    makefile = f"""SIM ?= icarus
TOPLEVEL_LANG ?= verilog
VERILOG_SOURCES += $(PWD)/{verilog_filename}
TOPLEVEL = {top_module}
MODULE = {test_module}

include $(shell cocotb-config --makefiles)/Makefile.sim

override COMPILE_ARGS += -g1995
"""
    path = os.path.join(cwd, "Makefile")
    with open(path, "w") as f:
        f.write(makefile)
    return path