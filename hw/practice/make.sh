#!/bin/sh
# A practice board ready to be placed: schematic, board, outline, layers, planes, classes. make.sh BOARD [DIR]
# With the board there already only the outline, the fixed parts, planes and classes are set again.
set -e
cd "$(dirname "$0")"; here=$PWD
b=$1; into=${2:-$HOME/PCBCraft}; d=$into/pocketcraft-$b; n=pocketcraft-$b
py=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
if [ ! -f "$d/$n.kicad_pcb" ]; then
python3 draw.py $b --into "$into"
case $b in main) layers=8; up=JLC08081H-1080;; *) layers=4; up=JLC04081H-3313;; esac
cd "$d"
pcbcraft new $n.kicad_sch --layers $layers --accept-erc   # the errors left are two pins of one chip's output joined: circuits.py
pcbcraft layers $n $layers --stackup $up
fresh=1
fi
cd "$d"
"$py" "$here/layout.py" $b $n.kicad_pcb
if [ -n "$fresh" ]; then
    pcbcraft planes $n $(python3 "$here/classes.py" $b $n.kicad_pcb --planes)
    [ $b != main ] || "$py" "$here/inner.py" $n.kicad_pcb
fi
python3 "$here/classes.py" $b $n.kicad_pcb --rules
python3 "$here/classes.py" $b $n.kicad_pcb > classes.json
pcbcraft classes $n --apply classes.json
pcbcraft fields $n
