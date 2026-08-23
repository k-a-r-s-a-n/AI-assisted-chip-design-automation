from app.sanitizers.clean_code import contains_systemverilog_keywords


def test_detects_logic_keyword():
    code = "module design(input logic a, output logic y);\nendmodule\n"
    found = contains_systemverilog_keywords(code)
    assert any("logic" in f for f in found)


def test_detects_always_comb():
    code = "module design(a,y);\nalways_comb y = a;\nendmodule\n"
    found = contains_systemverilog_keywords(code)
    assert any("always_comb" in f for f in found)


def test_clean_verilog2001_has_no_sv_keywords():
    code = "module design(input wire a, output wire y);\nassign y=a;\nendmodule\n"
    assert contains_systemverilog_keywords(code) == []
