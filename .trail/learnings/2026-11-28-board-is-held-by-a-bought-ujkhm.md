---
title: "Board is held by a bought standoff and screw, not a custom edge post"
author: Ujkhm
date: 2026-11-28
branch: main
id: l-776a84a7
scope: repo
status: active
replaces: l-a180fa23
src: agent
touches:
  - FreeCAD/README.md
  - FreeCAD/parts/pcb-edge-post/make_pcb_edge_post.py
  - FreeCAD/parts/pcb-edge-post/measure_step.py
  - FreeCAD/parts/pcb-edge-post/pcb-edge-post-profile.dxf
  - FreeCAD/parts/pcb-edge-post/pcb-edge-post.step
  - KiCad/.gitignore
  - README.md
  - README.zh-TW.md
---

## Decided
- The custom PCB edge post is gone. The board is held by an off-the-shelf M4x8 screw, two M4 washers (OD 14 mm), and a 10 mm standoff. The screw only captures the board edge so it cannot fall while the board is put in through the front door.
- Board-analysis JSON stays in KiCad/hot-air-reflow/analysis/.

## Tried and ruled out
- A machined 10 degree wedge on a 304 cylinder: the CNC quote was high, and the clamp only needs to keep the board from falling.
- Metal binder jetting: the published tolerance is about ±0.3 mm, larger than the wedge gap that made the board stay put.

## In the code
- Removed FreeCAD/parts/pcb-edge-post/.
