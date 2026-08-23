from unittest.mock import patch

from app.tools import icarus_wrapper
from app.tools.subprocess_safe import SafeRunResult


def test_elaboration_failure_detected():
    fake_result = SafeRunResult(
        command=["make"],
        returncode=1,
        stdout="ERROR: elaboration error: signal 'dut.clk' not found\nFAIL=1",
        stderr="",
        cwd="/tmp",
    )
    with patch(
        "app.tools.icarus_wrapper.tool_available", return_value=True
    ), patch(
        "app.tools.icarus_wrapper.run_safe", return_value=fake_result
    ):
        result = icarus_wrapper.run_cocotb_sim(
            "design.v", "test_design.py", cwd="/tmp"
        )
    assert result.passed is False
    assert result.error_category == "cocotb_elaboration_failure"


def test_missing_make_tool():
    with patch(
        "app.tools.icarus_wrapper.tool_available", return_value=False
    ):
        result = icarus_wrapper.run_cocotb_sim(
            "design.v", "test_design.py", cwd="/tmp"
        )
    assert result.passed is False
    assert result.error_category == "missing_environment_tool"