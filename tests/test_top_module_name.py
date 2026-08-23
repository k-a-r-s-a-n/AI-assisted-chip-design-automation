import pytest

from app.sanitizers.clean_code import clean_code, SanitizationError


def test_rejects_wrong_top_module_name():
    code = "module my_and_gate(input wire a, output wire y);\nassign y=a;\nendmodule\n"
    with pytest.raises(SanitizationError):
        clean_code(code, "verilog")


def test_accepts_exact_module_design_name():
    code = "module design(input wire a, output wire y);\nassign y=a;\nendmodule\n"
    result = clean_code(code, "verilog")
    assert "module design(" in result.code
