"""The inner planes of the eight-layer main board, each signal layer beside a ground plane: inner.py FILE.kicad_pcb
pcbcraft planes lays ground on In1 and In6 and +3V3 on In2; this moves +3V3 to In4 and lays ground on In3, so that In2 and In5 are free for tracks."""
import sys

import pcbnew

board = pcbnew.LoadBoard(sys.argv[1])
for z in list(board.Zones()):
    if z.GetIsRuleArea():
        continue
    if z.GetNetname() == "+3V3" and z.IsOnLayer(pcbnew.In2_Cu):
        z.SetLayer(pcbnew.In4_Cu)
    elif z.GetNetname() == "GND" and z.IsOnLayer(pcbnew.In1_Cu):
        ground = z.Duplicate(False) if z.Duplicate.__doc__ and "addToParentGroup" in z.Duplicate.__doc__ else z.Duplicate()
        ground = ground.Cast() if hasattr(ground, "Cast") else ground
        ground.SetLayer(pcbnew.In3_Cu)
        board.Add(ground)
board.Save(sys.argv[1])
