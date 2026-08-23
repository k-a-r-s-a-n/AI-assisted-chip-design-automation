"""Sanitization of raw LLM output before it ever reaches a compiler/simulator."""
from __future__ import annotations

import re
from dataclasses import dataclass

FENCE_RE = re.compile(r"```[a-zA-Z]*\n?|```", re.MULTILINE)

SV_ONLY_KEYWORDS = [
    r"\blogic\b", r"\balways_ff\b", r"\balways_comb\b", r"\balways_latch\b",
    r"\btypedef\b", r"\binterface\b", r"\bpackage\b", r"\bendpackage\b",
    r"\bimport\b", r"\bclass\b", r"\bstruct\b", r"\benum\b", r"\bunique\b",
    r"\bpriority\b", r"\bbit\b", r"\bbyte\b", r"\bshortint\b", r"\blongint\b",
    r"\bmodport\b",
]

ARTIFICIAL_DELAY_RE = re.compile(r"#\s*\d+")


class SanitizationError(Exception):
    """Raised when generated code fails structural validation."""


@dataclass
class SanitizedResult:
    code: str
    original: str
    lang: str


def _strip_fences_and_prose(text: str) -> str:
    if text is None:
        return ""
    stripped = text.strip()
    if "```" in stripped:
        blocks = re.findall(r"```[a-zA-Z]*\n?(.*?)```", stripped, re.DOTALL)
        if blocks:
            stripped = blocks[0]
        else:
            stripped = FENCE_RE.sub("", stripped)
    return stripped.strip()


def _count_module_declarations(code: str) -> int:
    return len(re.findall(r"\bmodule\s+\w+", code))


def _count_top_level_python_scripts(code: str) -> int:
    return len(re.findall(r"^import cocotb\b", code, re.MULTILINE))


def clean_code(source: str, lang: str) -> SanitizedResult:
    if lang not in ("verilog", "python"):
        raise ValueError("lang must be 'verilog' or 'python'")

    original = source or ""
    code = _strip_fences_and_prose(original)

    if not code.strip():
        raise SanitizationError(f"Empty {lang} response after cleaning.")

    if "```" in code:
        raise SanitizationError("Response still contains Markdown fences after cleaning.")

    if lang == "verilog":
        n_modules = _count_module_declarations(code)
        if n_modules == 0:
            raise SanitizationError("No 'module' declaration found in Verilog output.")
        if n_modules > 1:
            raise SanitizationError(
                "Multiple module declarations found — response may contain "
                "unrelated/concatenated programs."
            )
        if not re.search(r"\bmodule\s+design\s*\(", code):
            raise SanitizationError(
                "Top-level module must be declared exactly as 'module design(...)'."
            )
    else:
        if "import cocotb" not in code:
            raise SanitizationError("Cocotb testbench must import cocotb.")
        if "@cocotb.test()" not in code and "@cocotb.test" not in code:
            raise SanitizationError(
                "Cocotb testbench must contain a @cocotb.test() entry point."
            )
        if _count_top_level_python_scripts(code) > 1:
            raise SanitizationError(
                "Multiple independent Cocotb scripts detected in one response."
            )

    return SanitizedResult(code=code.strip() + "\n", original=original, lang=lang)


def contains_systemverilog_keywords(verilog_code: str) -> list:
    found = []
    for pattern in SV_ONLY_KEYWORDS:
        if re.search(pattern, verilog_code):
            keyword = pattern[2:-2]
            found.append(keyword)
    return found


def contains_artificial_delay(verilog_code: str) -> bool:
    code_no_comments = re.sub(r"//.*", "", verilog_code)
    code_no_comments = re.sub(r"/\*.*?\*/", "", code_no_comments, flags=re.DOTALL)
    return bool(ARTIFICIAL_DELAY_RE.search(code_no_comments))


def detect_missing_default_assignment(verilog_code: str) -> bool:
    blocks = re.findall(r"always\s*@\s*\(\s*\*\s*\)\s*(begin.*?end)", verilog_code,
                         re.DOTALL)
    risky = False
    for block in blocks:
        has_conditional = re.search(r"\b(if|case)\b", block)
        if not has_conditional:
            continue
        first_stmt_match = re.search(r"begin\s*(.*)", block, re.DOTALL)
        body = first_stmt_match.group(1) if first_stmt_match else block
        pre_conditional = body.split("if")[0].split("case")[0]
        if not re.search(r"\w+\s*<?=\s*", pre_conditional):
            risky = True
    return risky


def detect_reset_branch(verilog_code: str, active_low: bool) -> bool:
    pattern = r"if\s*\(\s*!\s*rst_n\s*\)" if active_low else r"if\s*\(\s*rst\s*\)"
    return bool(re.search(pattern, verilog_code))