from app.sanitizers.clean_code import (
    detect_missing_default_assignment, detect_reset_branch,
)


def test_detects_missing_default_assignment_latch_risk():
    code = """
    always @(*) begin
        if (sel)
            y = a;
    end
    """
    assert detect_missing_default_assignment(code) is True


def test_no_latch_risk_with_default_assignment():
    code = """
    always @(*) begin
        y = 1'b0;
        if (sel)
            y = a;
    end
    """
    assert detect_missing_default_assignment(code) is False


def test_detects_active_low_reset_branch():
    code = "always @(posedge clk or negedge rst_n) begin\n if (!rst_n) q <= 0; end\n"
    assert detect_reset_branch(code, active_low=True) is True


def test_detects_missing_active_high_reset_branch():
    code = "always @(posedge clk) begin\n q <= d; end\n"
    assert detect_reset_branch(code, active_low=False) is False
