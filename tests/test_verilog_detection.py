import pytest

from app.sanitizers.clean_code import clean_code, SanitizationError


def test_detects_missing_module_declaration():
    with pytest.raises(SanitizationError):
        clean_code("assign y = a & b;", "verilog")


def test_valid_module_design_detected():
    code = "module design(input wire a, output wire y);\nassign y=a;\nendmodule\n"
    result = clean_code(code, "verilog")
    assert "module design" in result.code
