import tempfile
from unittest.mock import patch

from app.orchestrator import Orchestrator, _MAX_ATTEMPTS
from app.tools.verilator_wrapper import LintResult


def test_never_exceeds_max_attempts():
    always_fail_lint = LintResult(
        tool_available=True, passed=False,
        errors=["%Error: bad verilog"],
        raw_stdout="", raw_stderr="", command=["verilator"],
    )
    with tempfile.TemporaryDirectory() as tmp:
        with patch("app.orchestrator.verilator_wrapper.run_lint",
                   return_value=always_fail_lint):
            orch = Orchestrator(run_dir=tmp, mock_mode=True)
            result = orch.run(
                "A 2-input AND gate with inputs a, b and output y."
            )
    assert len(result.attempts) == _MAX_ATTEMPTS
    assert result.final_status == "FAIL"


def test_max_attempts_is_fixed_not_user_configurable():
    import inspect
    sig = inspect.signature(Orchestrator.__init__)
    assert "max_attempts" not in sig.parameters


def test_spec_validation_fails_fast():
    with tempfile.TemporaryDirectory() as tmp:
        orch = Orchestrator(run_dir=tmp, mock_mode=True)
        result = orch.run("")
    assert result.final_status == "FAIL"
    assert len(result.attempts) == 0
    assert "empty" in result.failure_reason.lower()