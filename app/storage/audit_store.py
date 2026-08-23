"""Structured, secrets-free storage of run attempts, artifacts, and logs.

Multi-line strings are stored as arrays of lines so they render vertically
in the JSON viewer instead of as one long line with \\n escapes.
"""
from __future__ import annotations

import json
import os
import re
import time
from dataclasses import dataclass, field
from typing import Any

SECRET_KEY_PATTERNS = [
    re.compile(r"GROQ_API_KEY", re.IGNORECASE),
    re.compile(r"GEMINI_API_KEY", re.IGNORECASE),
    re.compile(r"OPENROUTER_API_KEY", re.IGNORECASE),
    re.compile(r"sk-[A-Za-z0-9]{10,}"),
    re.compile(r"AIza[A-Za-z0-9_\-]{10,}"),
    re.compile(r"gsk_[A-Za-z0-9]{10,}"),
]


def redact(text: str) -> str:
    if not text:
        return text
    redacted = text
    for pattern in SECRET_KEY_PATTERNS:
        redacted = pattern.sub("[REDACTED]", redacted)
    return redacted


def _as_lines(text: str) -> list:
    """Convert a multi-line string into a list of lines for readable JSON.

    Empty/None → empty list.
    Single-line strings still become a 1-element list for consistency.
    """
    if not text:
        return []
    redacted = redact(text)
    return redacted.rstrip("\n").split("\n")


@dataclass
class AttemptRecord:
    attempt_number: int
    original_spec: str
    designer_prompt: str = ""
    designer_raw_response: str = ""
    sanitized_verilog: str = ""
    verifier_prompt: str = ""
    verifier_raw_response: str = ""
    sanitized_testbench: str = ""
    lint_command: list = field(default_factory=list)
    lint_output: str = ""
    lint_status: str = "PENDING"
    compile_command: list = field(default_factory=list)
    compile_output: str = ""
    compile_status: str = "PENDING"
    simulation_command: list = field(default_factory=list)
    simulation_output: str = ""
    simulation_status: str = "PENDING"
    yosys_command: list = field(default_factory=list)
    yosys_output: str = ""
    yosys_status: str = "PENDING"
    error_category: str | None = None
    repair_prompt: str = ""
    repair_response: str = ""
    final_status: str = "IN_PROGRESS"
    execution_time_seconds: float = 0.0
    rules_applied: dict = field(default_factory=lambda: {
        "designer": "app/rules/rules_designer.txt",
        "verifier": "app/rules/rules_verifier.txt",
    })
    agent_map: dict = field(default_factory=lambda: {
        "verilog": "designer_agent (Groq / openai/gpt-oss-120b)",
        "testbench": "verifier_agent (Google Gemini 3.6 Flash Exp)",
    })


class AuditStore:
    def __init__(self, run_dir: str):
        self.run_dir = run_dir
        os.makedirs(run_dir, exist_ok=True)
        self.attempts: list[AttemptRecord] = []
        self.run_started_at = time.time()

    def new_attempt(self, attempt_number: int, original_spec: str) -> AttemptRecord:
        record = AttemptRecord(
            attempt_number=attempt_number,
            original_spec=original_spec,
        )
        self.attempts.append(record)
        return record

    def _yosys_summary(self, yosys_output: str) -> dict:
        if not yosys_output:
            return {}

        def _int(pattern):
            m = re.search(pattern, yosys_output)
            return int(m.group(1)) if m else None

        summary = {
            "wires":        _int(r"Number of wires:\s+(\d+)"),
            "wire_bits":    _int(r"Number of wire bits:\s+(\d+)"),
            "public_wires": _int(r"Number of public wires:\s+(\d+)"),
            "ports":        _int(r"Number of ports:\s+(\d+)"),
            "cells":        _int(r"Number of cells:\s+(\d+)"),
            "memories":     _int(r"Number of memories:\s+(\d+)"),
            "processes":    _int(r"Number of processes:\s+(\d+)"),
        }

        cell_types = {}
        cell_section = re.search(
            r"Number of cells:\s+\d+\n(.*?)(?:\n\s*\n|\nEnd of script|\Z)",
            yosys_output,
            re.DOTALL,
        )
        if cell_section:
            for line in cell_section.group(1).splitlines():
                m = re.match(r"\s+(\$?\w+)\s+(\d+)\s*$", line)
                if m:
                    cell_types[m.group(1)] = int(m.group(2))

        if cell_types:
            summary["cell_types"] = cell_types

        return {k: v for k, v in summary.items() if v is not None}

    def _sanitize_attempt(self, record: AttemptRecord) -> dict:
        nested = {
            "attempt_number": record.attempt_number,
            "final_status": record.final_status,
            "execution_time_seconds": round(record.execution_time_seconds, 3),
            "error_category": record.error_category,

            "spec": {
                "original": _as_lines(record.original_spec),
                "rules_applied": record.rules_applied,
                "agent_map": record.agent_map,
            },

            "designer": {
                "agent": record.agent_map.get("verilog", ""),
                "prompt": _as_lines(record.designer_prompt),
                "raw_response": _as_lines(record.designer_raw_response),
                "sanitized_verilog": _as_lines(record.sanitized_verilog),
            },

            "verifier": {
                "agent": record.agent_map.get("testbench", ""),
                "prompt": _as_lines(record.verifier_prompt),
                "raw_response": _as_lines(record.verifier_raw_response),
                "sanitized_testbench": _as_lines(record.sanitized_testbench),
            },

            "lint": {
                "status": record.lint_status,
                "command": record.lint_command,
                "output": _as_lines(record.lint_output),
            },

            "compile": {
                "status": record.compile_status,
                "command": record.compile_command,
                "output": _as_lines(record.compile_output),
            },

            "simulation": {
                "status": record.simulation_status,
                "command": record.simulation_command,
                "output": _as_lines(record.simulation_output),
            },

            "synthesis": {
                "status": record.yosys_status,
                "command": record.yosys_command,
                "summary": self._yosys_summary(record.yosys_output),
                "full_output": _as_lines(record.yosys_output),
            },

            "repair": {
                "prompt": _as_lines(record.repair_prompt),
                "response": _as_lines(record.repair_response),
            } if record.repair_prompt else None,
        }

        return {k: v for k, v in nested.items() if v is not None}

    def to_json(self) -> str:
        payload: dict[str, Any] = {
            "run_metadata": {
                "started_at": self.run_started_at,
                "started_at_iso": time.strftime(
                    "%Y-%m-%dT%H:%M:%S",
                    time.localtime(self.run_started_at),
                ),
                "run_dir": self.run_dir,
                "total_attempts": len(self.attempts),
                "final_status": (
                    self.attempts[-1].final_status if self.attempts else "UNKNOWN"
                ),
                "total_execution_seconds": round(
                    sum(a.execution_time_seconds for a in self.attempts), 3
                ),
            },
            "attempts": [self._sanitize_attempt(a) for a in self.attempts],
        }
        return json.dumps(payload, indent=2)

    def write_report(self, filename: str = "audit_report.json") -> str:
        path = os.path.join(self.run_dir, filename)
        with open(path, "w") as f:
            f.write(self.to_json())
        return path