import os
from unittest.mock import patch

from app.agents.designer_agent import DesignerAgent
from app.agents.verifier_agent import VerifierAgent


def test_designer_falls_back_to_mock_without_key():
    with patch.dict(os.environ, {}, clear=True):
        agent = DesignerAgent(mock_mode=False, api_key=None)
        resp = agent.generate("A 2-input AND gate.")
    assert "module design" in resp.raw_text


def test_verifier_falls_back_to_mock_without_key():
    with patch.dict(os.environ, {}, clear=True):
        agent = VerifierAgent(mock_mode=False, api_key=None)
        resp = agent.generate("A 2-input AND gate.")
    assert "import cocotb" in resp.raw_text


def test_designer_reads_key_from_env():
    with patch.dict(os.environ, {"GROQ_API_KEY": "gsk_fake123"}):
        agent = DesignerAgent(mock_mode=True)
    assert agent.api_key == "gsk_fake123"


def test_verifier_reads_key_from_env():
    with patch.dict(os.environ, {"GEMINI_API_KEY": "AIza_fake123"}):
        agent = VerifierAgent(mock_mode=True)
    assert agent.api_key == "AIza_fake123"
