# OpenSTA Extension Blueprint (Optional, Not Implemented)

This document describes how to extend the pipeline with static timing
analysis (STA) using OpenSTA. This is a blueprint only — timing results
must never be presented in the UI unless every required file and tool is
actually available and verified at runtime.

## Prerequisites
- A synthesized gate-level netlist (extend yosys_wrapper.py to emit a
  netlist targeting a real standard-cell library).
- A .lib (Liberty) timing library file for the target PDK, e.g. SkyWater
  130nm (sky130_fd_sc_hd__tt_025C_1v80.lib).
- SDC clock definitions and I/O constraints file.
- PDK files kept in a separate directory: pdk/sky130/lib/*.lib, etc.

## Example command flow (documentation only)