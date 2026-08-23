"""Integration test using the known-good AND example. Skipped unless
iverilog, make, and a cocotb installation are all present."""
import shutil
import tempfile

import pytest

from app.tools.subprocess_safe import tool_available

REQUIRED_TOOLS = ["iverilog", "make"]

pytestmark = pytest.mark.skipif(
    not all(tool_available(t) for t in REQUIRED_TOOLS),
    reason="Required simulation tools not installed in this environment.",
)


def test_known_good_and_gate_passes_lint_compile_sim():
    from app.tools import icarus_wrapper, verilator_wrapper

    with tempfile.TemporaryDirectory() as tmp:
        shutil.copy("examples/known_good_and/design.v", tmp)
        shutil.copy("examples/known_good_and/test_design.py", tmp)

        design_path = f"{tmp}/design.v"

        if tool_available("verilator"):
            lint = verilator_wrapper.run_lint(design_path, cwd=tmp)
            assert lint.passed

        compile_result = icarus_wrapper.compile_design(design_path, cwd=tmp)
        assert compile_result.passed

        icarus_wrapper.write_cocotb_makefile(tmp, "design.v", "test_design")
        sim_result = icarus_wrapper.run_cocotb_sim(design_path, f"{tmp}/test_design.py",
                                                     cwd=tmp)
        assert sim_result.passed
