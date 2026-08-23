import pytest

from app.sanitizers.clean_code import clean_code, SanitizationError

GOOD_VERILOG = "module design(input wire a, output wire y);\nassign y = a;\nendmodule\n"
GOOD_PYTHON = "import cocotb\n\n@cocotb.test()\nasync def test_x(dut):\n    pass\n"


def test_removes_markdown_fences():
    fenced = f"```verilog\n{GOOD_VERILOG}```"
    result = clean_code(fenced, "verilog")
    assert "```" not in result.code
    assert "module design" in result.code


def test_removes_conversational_prose():
    text = f"Sure, here is the Verilog:\n```verilog\n{GOOD_VERILOG}```\nLet me know if you need changes!"
    result = clean_code(text, "verilog")
    assert result.code.strip().startswith("module design")


def test_rejects_empty_response():
    with pytest.raises(SanitizationError):
        clean_code("   \n  ", "verilog")


def test_rejects_multiple_concatenated_files():
    combined = GOOD_VERILOG + "\nmodule other(input wire c);\nendmodule\n"
    with pytest.raises(SanitizationError):
        clean_code(combined, "verilog")


def test_python_multiple_files_rejected():
    combined = GOOD_PYTHON + "\n" + GOOD_PYTHON
    with pytest.raises(SanitizationError):
        clean_code(combined, "python")


def test_stores_original_raw_response():
    fenced = f"```verilog\n{GOOD_VERILOG}```"
    result = clean_code(fenced, "verilog")
    assert result.original == fenced
