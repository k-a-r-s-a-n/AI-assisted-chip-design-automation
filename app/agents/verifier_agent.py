"""Verifier Agent (Agent B): Google Gemini 3.6 Flash.
Independent Cocotb testbench from spec only. Never receives Designer Verilog.
"""
from __future__ import annotations

import os
from pathlib import Path

from app.agents.agent_base import (
    BaseAgent, AgentResponse, call_with_backoff,
    PermanentAPIError, TransientAPIError,
)

RULES_PATH = Path(__file__).resolve().parent.parent / "rules" / "rules_verifier.txt"

MOCK_AND_TESTBENCH = '''import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_and_gate(dut):
    """Independent testbench for a 2-input AND gate (design)."""
    cases = [(0, 0, 0), (0, 1, 0), (1, 0, 0), (1, 1, 1)]
    for a, b, expected in cases:
        dut.a.value = a
        dut.b.value = b
        await Timer(1, units="ns")
        assert int(dut.y.value) == expected, (
            f"AND gate failed: a={a} b={b} expected={expected} "
            f"got={int(dut.y.value)}"
        )
'''


class VerifierAgent(BaseAgent):
    name = "verifier"

    def __init__(self, mock_mode: bool = False,
                 api_key: str | None = None,
                 model: str | None = None):
        super().__init__(mock_mode=mock_mode)
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY")
        self.model = model or os.environ.get("GEMINI_MODEL",
                                                "gemini-3.7-flash")

    def _load_rules(self) -> str:
        return RULES_PATH.read_text()

    def build_prompt(self, spec: str,
                     dut_interface: str | None = None,
                     repair_context: str | None = None) -> str:
        rules = self._load_rules()
        prompt = f"{rules}\n\nORIGINAL USER HARDWARE SPECIFICATION:\n{spec}\n\n"
        if dut_interface:
            prompt += (
                "DUT PORT INTERFACE (port names/directions/widths ONLY — "
                "no implementation details, no internal logic):\n"
                f"{dut_interface}\n\n"
            )
        prompt += (
            "Return ONLY the raw Python Cocotb testbench source. "
            "No Markdown fences, no explanation, no comments about your process. "
            "Start the response directly with 'import cocotb'."
        )
        if repair_context:
            prompt = f"{repair_context}\n\n{prompt}"
        return prompt

    def _call_api(self, prompt: str) -> str:
        import time
        time.sleep(4)  # Free-tier rate protection (~15 RPM safe)
        if self.mock_mode or not self.api_key:
            return MOCK_AND_TESTBENCH
        try:
            import google.generativeai as genai
        except ImportError as exc:
            raise PermanentAPIError(
                "google-generativeai not installed. "
                "Run: pip install google-generativeai==0.8.3"
            ) from exc

        try:
            genai.configure(api_key=self.api_key)
            model = genai.GenerativeModel(self.model)
            resp = model.generate_content(
                prompt,
                request_options={"timeout": 30},
                generation_config={
                    "temperature": 0.2,
                    "max_output_tokens": 4096,
                },
            )
            return resp.text
        except Exception as exc:
            msg = str(exc).lower()
            if any(k in msg for k in ("api key", "permission", "401", "403",
                                       "invalid", "authentication",
                                       "unauthenticated")):
                raise PermanentAPIError(str(exc)) from exc
            raise TransientAPIError(str(exc)) from exc

    def generate(self, spec: str,
                 dut_interface: str | None = None,
                 repair_context: str | None = None) -> AgentResponse:
        prompt = self.build_prompt(spec, dut_interface, repair_context)
        return call_with_backoff(
            fn=lambda: self._call_api(prompt),
            agent_name=self.name,
            model=self.model,
        )
