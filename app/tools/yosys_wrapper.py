"""Yosys RTL synthesis / resource-estimate driver."""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field

from app.tools.subprocess_safe import run_safe, tool_available

SYNTH_SCRIPT_TEMPLATE = """read_verilog {verilog_path}
hierarchy -top design
proc
opt
flatten
opt
stat
"""


@dataclass
class YosysStats:
    num_wires: int | None = None
    num_wire_bits: int | None = None
    num_public_wires: int | None = None
    num_cells: int | None = None
    cell_type_counts: dict = field(default_factory=dict)
    num_memories: int | None = None
    num_processes: int | None = None


@dataclass
class YosysResult:
    tool_available: bool
    passed: bool
    stats: YosysStats = field(default_factory=YosysStats)
    raw_stdout: str = ""
    raw_stderr: str = ""
    command: list = field(default_factory=list)
    label: str = "Yosys RTL synthesis/resource estimates"


def _parse_stats(stdout: str) -> YosysStats:
    stats = YosysStats()

    def _int(pattern):
        m = re.search(pattern, stdout)
        return int(m.group(1)) if m else None

    stats.num_wires = _int(r"Number of wires:\s+(\d+)")
    stats.num_wire_bits = _int(r"Number of wire bits:\s+(\d+)")
    stats.num_public_wires = _int(r"Number of public wires:\s+(\d+)")
    stats.num_cells = _int(r"Number of cells:\s+(\d+)")
    stats.num_memories = _int(r"Number of memories:\s+(\d+)")
    stats.num_processes = _int(r"Number of processes:\s+(\d+)")

    cell_section = re.search(r"Number of cells:.*?\n(.*?)(\n\n|\Z)",
                              stdout, re.DOTALL)
    if cell_section:
        for line in cell_section.group(1).splitlines():
            m = re.match(r"\s*(\$?\w+)\s+(\d+)", line)
            if m:
                stats.cell_type_counts[m.group(1)] = int(m.group(2))
    return stats


def run_synthesis(verilog_path: str, cwd: str, timeout: int = 15) -> YosysResult:
    if not tool_available("yosys"):
        return YosysResult(tool_available=False, passed=False,
                            raw_stderr="yosys not installed")

    script_path = os.path.join(cwd, "synth.ys")
    with open(script_path, "w") as f:
        f.write(SYNTH_SCRIPT_TEMPLATE.format(verilog_path=verilog_path))

    args = ["yosys", "-s", script_path]
    result = run_safe(args, cwd=cwd, timeout=timeout)
    passed = result.returncode == 0 and "ERROR" not in result.stdout

    return YosysResult(
        tool_available=True, passed=passed,
        stats=_parse_stats(result.stdout) if passed else YosysStats(),
        raw_stdout=result.stdout, raw_stderr=result.stderr, command=args,
    )