"""Designer Agent (Agent A): Groq + Llama 3.3 70B. Spec -> raw Verilog."""
from __future__ import annotations

import os
from pathlib import Path

from app.agents.agent_base import (
    BaseAgent, AgentResponse, call_with_backoff,
    PermanentAPIError, TransientAPIError,
)

RULES_PATH = Path(__file__).resolve().parent.parent / "rules" / "rules_designer.txt"

MOCK_AND_GATE = """module design(input wire a, input wire b, output wire y);
    assign y = a & b;
endmodule
"""


class DesignerAgent(BaseAgent):
    name = "designer"

    def __init__(self, mock_mode: bool = False, api_key: str | None = None,
                 model: str | None = None):
        super().__init__(mock_mode=mock_mode)
        self.api_key = api_key or os.environ.get("GROQ_API_KEY")
        self.model = model or os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b")

    def _load_rules(self) -> str:
        return RULES_PATH.read_text()

    def build_prompt(self, spec: str, repair_context: str | None = None) -> str:
        rules = self._load_rules()
        prompt = (
            f"{rules}\n\n"
            f"USER HARDWARE SPECIFICATION:\n{spec}\n\n"
            "Return ONLY the raw Verilog source for module design. "
            "No Markdown fences, no explanation."
        )
        if repair_context:
            prompt = f"{repair_context}\n\n{prompt}"
        return prompt

    def _call_api(self, prompt: str) -> str:
        if self.mock_mode or not self.api_key:
            return MOCK_AND_GATE
        try:
            from groq import Groq
        except ImportError as e:
            raise PermanentAPIError(f"groq package not installed: {e}")

        client = Groq(api_key=self.api_key)
        try:
            resp = client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.2,
                timeout=30,
            )
            return resp.choices[0].message.content
        except Exception as e:
            msg = str(e).lower()
            if "auth" in msg or "invalid api key" in msg or "401" in msg:
                raise PermanentAPIError(str(e)) from e
            raise TransientAPIError(str(e)) from e

    def generate(self, spec: str, repair_context: str | None = None) -> AgentResponse:
        prompt = self.build_prompt(spec, repair_context)
        return call_with_backoff(
            fn=lambda: self._call_api(prompt),
            agent_name=self.name,
            model=self.model,
        )