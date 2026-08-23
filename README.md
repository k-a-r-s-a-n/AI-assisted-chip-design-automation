# Adversarial Two-Agent Verilog Design & Verification Pipeline

A Streamlit web application that pairs an independent **Designer** agent
(Groq / gpt-oss-120b) with an independent **Verifier** agent (Google
Gemini 3.6 Flash) to generate Verilog RTL and a Cocotb testbench from the
same natural-language hardware specification — without the Verifier ever
seeing the Designer's implementation.

The pipeline lints with **Verilator**, compiles and simulates with
**Icarus Verilog + Cocotb**, and estimates resources with **Yosys**,
using a bounded, auditable, surgical self-correction loop.

---

## Why two independent agents?

A single LLM asked to both design and test its own hardware tends to
write tests that match its own (possibly wrong) mental model of the
design — shared blind spots go undetected.

Here, the Verifier receives only:
- the **original specification**, and
- (when necessary) the DUT's **port list**

It never receives the Designer's Verilog implementation or comments.
The two agents come from **different providers** (Groq and Google) to
maximize adversarial independence.

This reduces *shared-model bias* but **does not guarantee correctness**:
both agents can still misread the spec the same way, and passing
simulation is not a formal correctness proof.

---

## Install (Ubuntu 22.04+ / WSL2, Python 3.10+)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in GROQ_API_KEY and GEMINI_API_KEY
sudo apt-get update && sudo apt-get install -y iverilog verilator yosys make
pip install cocotb