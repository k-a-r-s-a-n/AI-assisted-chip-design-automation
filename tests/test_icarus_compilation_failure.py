from unittest.mock import patch

from app.tools import icarus_wrapper
from app.tools.subprocess_safe import SafeRunResult


def test_compile_missing_tool():
    with patch("app.tools.icarus_wrapper.tool_available", return_value=False):
        result = icarus_wrapper.compile_design("design.v", cwd="/tmp")
    assert result.tool_available is False
    assert result.passed is False


def test_compile_syntax_error():
    fake_result = SafeRunResult(
        command=["iverilog"], returncode=1,
        stdout="", stderr="design.v:3: syntax error", cwd="/tmp",
    )
    with patch("app.tools.icarus_wrapper.tool_available", return_value=True), \
         patch("app.tools.icarus_wrapper.run_safe", return_value=fake_result):
        result = icarus_wrapper.compile_design("design.v", cwd="/tmp")
    assert result.passed is False
    assert "syntax error" in result.raw_stderr


def test_compile_success():
    fake_result = SafeRunResult(
        command=["iverilog"], returncode=0, stdout="", stderr="", cwd="/tmp",
    )
    with patch("app.tools.icarus_wrapper.tool_available", return_value=True), \
         patch("app.tools.icarus_wrapper.run_safe", return_value=fake_result):
        result = icarus_wrapper.compile_design("design.v", cwd="/tmp")
    assert result.passed is True
