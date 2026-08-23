"""Core adversarial pipeline with surgical single-repair retry logic.

Fixed internal policy: 2 attempts maximum, not user-configurable.
Attempt 1 = initial generation. Attempt 2 = one targeted repair.
"""
from __future__ import annotations

import os
import re
import time
from dataclasses import dataclass, field

from app.agents.designer_agent import DesignerAgent
from app.agents.verifier_agent import VerifierAgent
from app.agents.agent_base import PermanentAPIError, TransientAPIError
from app.sanitizers.clean_code import clean_code, SanitizationError
from app.storage.audit_store import AuditStore
from app.tools.subprocess_safe import sanitize_filename
from app.tools import verilator_wrapper, icarus_wrapper, yosys_wrapper

# Fixed internal policy — not user-configurable
_MAX_ATTEMPTS = 2

# Failures where retrying will not help
NON_RETRYABLE = {
    "api_failure_permanent",
    "missing_environment_tool",
    "simulation_timeout",
    "invalid_spec",
    "repeated_identical_output",
}

# Which agent(s) to re-call for each failure type
REPAIR_AGENT_MAP = {
    "sanitization_failure":         "designer",
    "lint_failure":                 "designer",
    "verilog_compilation_failure":  "designer",
    "cocotb_elaboration_failure":   "verifier",
    "assertion_failure":            "both",
    "rate_limit_designer":          "designer",
    "rate_limit_verifier":          "verifier",
}

# Targeted repair prompt templates by failure type
REPAIR_TEMPLATES = {
    "lint_failure": (
        "The Verilog you generated has these exact lint errors:\n{tool_output}\n\n"
        "Fix ONLY these lint errors. Do not change the module interface. "
        "Do not change working logic. Make the minimal change needed."
    ),
    "verilog_compilation_failure": (
        "iverilog compilation failed with this exact error:\n{tool_output}\n\n"
        "Fix ONLY this compilation error. "
        "Preserve module design(...) port declaration exactly."
    ),
    "sanitization_failure": (
        "Your previous response could not be parsed as valid Verilog.\n"
        "Reason: {tool_output}\n\n"
        "Return ONLY raw Verilog source. No Markdown. No explanation. "
        "The module must be declared as: module design(...);"
    ),
    "cocotb_elaboration_failure": (
        "Cocotb could not elaborate the testbench. Error:\n{tool_output}\n\n"
        "The DUT port interface is:\n{dut_interface}\n\n"
        "Fix the testbench to use exactly these port names. "
        "Do not change test logic."
    ),
    "assertion_failure": (
        "The simulation ran but assertions failed:\n{tool_output}\n\n"
        "Review the original specification carefully and correct the logic. "
        "Do not change the module port declarations."
    ),
    "default": (
        "Attempt 1 failed with error: {category}\n"
        "Tool output:\n{tool_output}\n\n"
        "Correct the implementation based on this feedback."
    ),
}


def _build_repair_prompt(category: str, tool_output: str,
                          dut_interface: str = "") -> str:
    template = REPAIR_TEMPLATES.get(category, REPAIR_TEMPLATES["default"])
    return template.format(
        tool_output=tool_output[:2000],
        category=category,
        dut_interface=dut_interface,
    )


def _is_duplicate(new_code: str, previous_codes: list) -> bool:
    """Detect if repair produced identical output to a previous attempt."""
    normalized_new = " ".join(new_code.split())
    return any(" ".join(p.split()) == normalized_new for p in previous_codes)


def extract_ports(verilog_code: str) -> str:
    """Extract only module design(...) port list — no internals."""
    m = re.search(r"module\s+design\s*\((.*?)\)\s*;", verilog_code, re.DOTALL)
    return m.group(1).strip() if m else ""


def classify_failure(stage: str, output: str, timed_out: bool = False) -> str:
    if stage == "designer_api":
        return "rate_limit_designer"
    if stage == "verifier_api":
        return "rate_limit_verifier"
    if stage == "sanitize":
        return "sanitization_failure"
    if stage == "lint":
        return "lint_failure"
    if stage == "compile":
        return "verilog_compilation_failure"
    if stage == "sim":
        if timed_out:
            return "simulation_timeout"
        if "elaboration" in output.lower():
            return "cocotb_elaboration_failure"
        return "assertion_failure"
    if stage == "synth":
        return "synthesis_failure"
    return "invalid_ai_response"


def validate_spec(spec: str) -> tuple:
    if not spec or not spec.strip():
        return False, "Specification cannot be empty."
    if len(spec.strip()) < 10:
        return False, "Specification is too short to be meaningful."
    if len(spec) > 5000:
        return False, "Specification too long — please keep it under 5000 characters."
    return True, ""


@dataclass
class PipelineResult:
    final_status: str
    failure_reason: str = ""
    attempts: list = field(default_factory=list)
    run_dir: str = ""
    audit_json_path: str = ""


class Orchestrator:
    """max_attempts is intentionally not a parameter — fixed internal policy."""

    def __init__(self, run_dir: str, mock_mode: bool = False,
                  enable_synthesis: bool = True):
        self.run_dir = run_dir
        os.makedirs(run_dir, exist_ok=True)
        self.mock_mode = mock_mode
        self.enable_synthesis = enable_synthesis
        self.audit = AuditStore(run_dir)
        self.designer = DesignerAgent(mock_mode=mock_mode)
        self.verifier = VerifierAgent(mock_mode=mock_mode)

    def run(self, spec: str) -> PipelineResult:
        valid, reason = validate_spec(spec)
        if not valid:
            return PipelineResult(
                final_status="FAIL",
                failure_reason=reason,
                run_dir=self.run_dir,
                audit_json_path=self.audit.write_report(),
            )

        prev_verilog_codes: list = []
        prev_testbench_codes: list = []
        cached_verilog = None
        cached_testbench = None
        cached_dut_interface = ""
        repair_context_designer = None
        repair_context_verifier = None
        last_failure_category = ""
        last_tool_output = ""
        last_record = None

        for attempt_n in range(1, _MAX_ATTEMPTS + 1):
            record = self.audit.new_attempt(attempt_n, spec)
            start = time.time()
            last_record = record

            try:
                result = self._run_attempt(
                    spec=spec,
                    record=record,
                    repair_context_designer=repair_context_designer,
                    repair_context_verifier=repair_context_verifier,
                    cached_verilog=cached_verilog,
                    cached_testbench=cached_testbench,
                    prev_verilog_codes=prev_verilog_codes,
                    prev_testbench_codes=prev_testbench_codes,
                )
            except PermanentAPIError as exc:
                record.error_category = "api_failure_permanent"
                record.final_status = "FAIL"
                record.compile_output = f"Permanent API error: {exc}"
                record.execution_time_seconds = time.time() - start
                break

            record.execution_time_seconds = time.time() - start

            if result["status"] == "PASS":
                record.final_status = "PASS"
                break

            record.final_status = "FAIL"
            last_failure_category = result["category"]
            last_tool_output = result["tool_output"]

            if result.get("verilog"):
                cached_verilog = result["verilog"]
                cached_dut_interface = result.get("dut_interface", "")
                prev_verilog_codes.append(cached_verilog)
            if result.get("testbench"):
                cached_testbench = result["testbench"]
                prev_testbench_codes.append(cached_testbench)

            if last_failure_category in NON_RETRYABLE:
                break

            if attempt_n < _MAX_ATTEMPTS:
                time.sleep(3)  # Rate-limit prevention between attempts
                repair_agent = REPAIR_AGENT_MAP.get(last_failure_category, "both")
                repair_prompt = _build_repair_prompt(
                    last_failure_category, last_tool_output, cached_dut_interface
                )
                record.repair_prompt = repair_prompt

                if repair_agent in ("designer", "both"):
                    repair_context_designer = repair_prompt
                    cached_verilog = None
                if repair_agent in ("verifier", "both"):
                    repair_context_verifier = repair_prompt
                    cached_testbench = None

        final_status = last_record.final_status if last_record else "FAIL"
        failure_reason = ""
        if final_status == "FAIL":
            failure_reason = self._explain_failure(last_failure_category)

        audit_path = self.audit.write_report()
        return PipelineResult(
            final_status=final_status,
            failure_reason=failure_reason,
            attempts=self.audit.attempts,
            run_dir=self.run_dir,
            audit_json_path=audit_path,
        )

    def _explain_failure(self, category: str) -> str:
        explanations = {
            "api_failure_permanent": (
                "API authentication failed. Check your API keys in .env."
            ),
            "missing_environment_tool": (
                "A required tool (iverilog, verilator, or yosys) is not "
                "installed. Run: sudo apt-get install iverilog verilator yosys"
            ),
            "simulation_timeout": (
                "Simulation timed out. This is likely an environment issue."
            ),
            "lint_failure": (
                "The generated Verilog could not pass lint after one repair "
                "attempt. The design may have structural issues."
            ),
            "repeated_identical_output": (
                "The repair attempt produced identical code. Cannot self-correct."
            ),
            "assertion_failure": (
                "The testbench assertions failed. The generated logic may not "
                "match the specification."
            ),
        }
        return explanations.get(
            category,
            f"Pipeline failed at stage: {category}. See attempt logs for details."
        )

    def _run_attempt(self, spec, record, repair_context_designer,
                      repair_context_verifier, cached_verilog, cached_testbench,
                      prev_verilog_codes, prev_testbench_codes):
        # ── Designer ──
        if cached_verilog is None:
            record.designer_prompt = self.designer.build_prompt(
                spec, repair_context_designer
            )
            try:
                designer_resp = self.designer.generate(spec, repair_context_designer)
            except TransientAPIError as exc:
                record.error_category = "rate_limit_designer"
                record.designer_raw_response = str(exc)
                return {"status": "FAIL", "category": "rate_limit_designer",
                        "tool_output": str(exc)}
            record.designer_raw_response = designer_resp.raw_text

            try:
                san_v = clean_code(designer_resp.raw_text, "verilog")
            except SanitizationError as exc:
                record.error_category = "sanitization_failure"
                record.compile_output = str(exc)
                return {"status": "FAIL", "category": "sanitization_failure",
                        "tool_output": str(exc)}

            if _is_duplicate(san_v.code, prev_verilog_codes):
                record.error_category = "repeated_identical_output"
                return {"status": "FAIL", "category": "repeated_identical_output",
                        "tool_output": "Repair produced identical Verilog."}

            record.sanitized_verilog = san_v.code
            verilog_code = san_v.code
        else:
            verilog_code = cached_verilog
            record.sanitized_verilog = verilog_code
            record.designer_prompt = "(reused from previous attempt)"

        design_path = os.path.join(self.run_dir, sanitize_filename("design.v"))
        with open(design_path, "w") as f:
            f.write(verilog_code)

        dut_interface = extract_ports(verilog_code)

        # ── Verilator lint ──
        lint_result = verilator_wrapper.run_lint(design_path, cwd=self.run_dir)
        record.lint_command = lint_result.command
        record.lint_output = lint_result.raw_stdout + "\n" + lint_result.raw_stderr

        if not lint_result.tool_available:
            record.lint_status = "WARNING"
            record.error_category = "missing_environment_tool"
            return {"status": "FAIL", "category": "missing_environment_tool",
                    "tool_output": "Verilator not installed.",
                    "verilog": verilog_code, "dut_interface": dut_interface}

        record.lint_status = "PASS" if lint_result.passed else "FAIL"
        if not lint_result.passed:
            record.error_category = "lint_failure"
            lint_errors = "\n".join(lint_result.errors)
            return {"status": "FAIL", "category": "lint_failure",
                    "tool_output": lint_errors or record.lint_output,
                    "verilog": verilog_code, "dut_interface": dut_interface}

        # ── Verifier ──
        if cached_testbench is None:
            record.verifier_prompt = self.verifier.build_prompt(
                spec, dut_interface, repair_context_verifier
            )
            try:
                verifier_resp = self.verifier.generate(
                    spec, dut_interface, repair_context_verifier
                )
            except TransientAPIError as exc:
                record.error_category = "rate_limit_verifier"
                record.verifier_raw_response = str(exc)
                return {"status": "FAIL", "category": "rate_limit_verifier",
                        "tool_output": str(exc), "verilog": verilog_code,
                        "dut_interface": dut_interface}
            record.verifier_raw_response = verifier_resp.raw_text

            try:
                san_tb = clean_code(verifier_resp.raw_text, "python")
            except SanitizationError as exc:
                record.error_category = "sanitization_failure"
                return {"status": "FAIL", "category": "sanitization_failure",
                        "tool_output": str(exc), "verilog": verilog_code,
                        "dut_interface": dut_interface}

            if _is_duplicate(san_tb.code, prev_testbench_codes):
                record.error_category = "repeated_identical_output"
                return {"status": "FAIL", "category": "repeated_identical_output",
                        "tool_output": "Repair produced identical testbench."}

            record.sanitized_testbench = san_tb.code
            testbench_code = san_tb.code
        else:
            testbench_code = cached_testbench
            record.sanitized_testbench = testbench_code
            record.verifier_prompt = "(reused from previous attempt)"

        tb_path = os.path.join(self.run_dir, sanitize_filename("test_design.py"))
        with open(tb_path, "w") as f:
            f.write(testbench_code)

        # ── Icarus compile ──
        compile_result = icarus_wrapper.compile_design(design_path, cwd=self.run_dir)
        record.compile_command = compile_result.command
        record.compile_output = (
            compile_result.raw_stdout + "\n" + compile_result.raw_stderr
        )

        if not compile_result.tool_available:
            record.compile_status = "WARNING"
            record.error_category = "missing_environment_tool"
            return {"status": "FAIL", "category": "missing_environment_tool",
                    "tool_output": "iverilog not installed."}

        record.compile_status = "PASS" if compile_result.passed else "FAIL"
        if not compile_result.passed:
            record.error_category = "verilog_compilation_failure"
            return {"status": "FAIL", "category": "verilog_compilation_failure",
                    "tool_output": record.compile_output.strip(),
                    "verilog": verilog_code, "dut_interface": dut_interface}

        # ── Cocotb simulation ──
        icarus_wrapper.write_cocotb_makefile(self.run_dir, "design.v", "test_design")
        sim_result = icarus_wrapper.run_cocotb_sim(
    design_path, tb_path, cwd=self.run_dir,
)
        record.simulation_command = sim_result.command
        record.simulation_output = (
            sim_result.raw_stdout + "\n" + sim_result.raw_stderr
        )
        record.simulation_status = "PASS" if sim_result.passed else "FAIL"

        if not sim_result.passed:
            cat = sim_result.error_category or classify_failure(
                "sim", record.simulation_output, sim_result.timed_out
            )
            record.error_category = cat
            return {"status": "FAIL", "category": cat,
                    "tool_output": record.simulation_output.strip(),
                    "verilog": verilog_code, "testbench": testbench_code,
                    "dut_interface": dut_interface}

        # ── Yosys (informational) ──
        if self.enable_synthesis:
            yosys_result = yosys_wrapper.run_synthesis(design_path, cwd=self.run_dir)
            record.yosys_command = yosys_result.command
            record.yosys_output = (
                yosys_result.raw_stdout + "\n" + yosys_result.raw_stderr
            )
            record.yosys_status = (
                "PASS" if yosys_result.passed
                else ("WARNING" if not yosys_result.tool_available else "FAIL")
            )

        return {"status": "PASS", "category": "", "tool_output": "",
                "verilog": verilog_code, "testbench": testbench_code,
                "dut_interface": dut_interface}