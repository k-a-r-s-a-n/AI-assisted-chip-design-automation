from unittest.mock import patch

from app.tools import verilator_wrapper
from app.tools.subprocess_safe import SafeRunResult


def test_lint_reports_missing_tool():
    with patch("app.tools.verilator_wrapper.tool_available", return_value=False):
        result = verilator_wrapper.run_lint("design.v", cwd="/tmp")
    assert result.tool_available is False
    assert result.fallback_used is True
    assert result.passed is False


def test_lint_failure_on_serious_warning():
    fake_result = SafeRunResult(
        command=["verilator"], returncode=0,
        stdout="%Warning-LATCH: inferred latch on signal y\n",
        stderr="", cwd="/tmp",
    )
    with patch("app.tools.verilator_wrapper.tool_available", return_value=True), \
         patch("app.tools.verilator_wrapper.run_safe", return_value=fake_result):
        result = verilator_wrapper.run_lint("design.v", cwd="/tmp")
    assert result.passed is False
    assert any("LATCH" in w for w in result.errors)


def test_lint_passes_clean_output():
    fake_result = SafeRunResult(
        command=["verilator"], returncode=0, stdout="", stderr="", cwd="/tmp",
    )
    with patch("app.tools.verilator_wrapper.tool_available", return_value=True), \
         patch("app.tools.verilator_wrapper.run_safe", return_value=fake_result):
        result = verilator_wrapper.run_lint("design.v", cwd="/tmp")
    assert result.passed is True
