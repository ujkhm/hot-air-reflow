---
title: PCB edge post sits with the oven model and board analysis stays beside the KiCad project
author: Ujkhm
date: 2026-11-28
branch: main
id: l-a180fa23
scope: repo
status: active
src: agent
touches:
  - Code/STM32/README.md
  - FreeCAD/README.md
  - FreeCAD/hot-air-reflow.FCStd
  - FreeCAD/impeller-flat.dxf
  - KiCad/.gitignore
  - KiCad/README.md
  - KiCad/hot-air-reflow/fp-lib-table
  - KiCad/hot-air-reflow/hot-air-reflow.kicad_pcb
  - KiCad/hot-air-reflow/hot-air-reflow.kicad_pro
  - KiCad/hot-air-reflow/hot-air-reflow.kicad_sch
---

## Decided
- The PCB edge post solid, profile, and generator live in FreeCAD/parts/pcb-edge-post/. Machined parts sit with the oven model.
- Board-analysis JSON stays in KiCad/hot-air-reflow/analysis/. The toolchain writes analysis/ beside the .kicad_pcb when the command is run from the KiCad project folder.

## Tried and ruled out
- A repo-root cad/ folder: the layout README never listed it, so the step file could not be found.
- A second analysis/ at the repo root: that copy was produced by running the toolchain from the wrong directory.

## Watch out
- dump_coords lists only .FCStd files directly in FreeCAD/, not inside parts/.
- Do not run the PCB analysis toolchain from the repo root; it recreates analysis/ there.

## In the code
- FreeCAD/parts/pcb-edge-post/pcb-edge-post.step
- measure_step.py reads the STEP next to itself.
