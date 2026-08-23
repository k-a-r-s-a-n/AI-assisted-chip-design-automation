from app.sanitizers.clean_code import contains_artificial_delay


def test_detects_hash_delay():
    code = "always @(*) begin\n  #10 y = a;\nend\n"
    assert contains_artificial_delay(code) is True


def test_ignores_delay_in_comment():
    code = "// example: #10 delay is forbidden\nassign y = a;\n"
    assert contains_artificial_delay(code) is False


def test_clean_code_has_no_delay():
    code = "assign y = a & b;\n"
    assert contains_artificial_delay(code) is False
