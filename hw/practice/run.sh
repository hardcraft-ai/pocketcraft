#!/bin/sh
# Place the small parts of a practice board, one side at a time, route it, then check it with KiCad too. run.sh BOARD [place|route]
n=pocketcraft-$1; here=$(cd "$(dirname "$0")"; pwd); f=$HOME/PCBCraft/$n/$n.kicad_pcb
py=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
if [ "$2" != route ]; then
    for side in front back; do
        "$py" "$here/layout.py" $1 $f $side 2>/dev/null && pcbcraft place $n --gpu --anyway | grep -E '^(place|legal|crowd|check)'
    done
    "$py" "$here/layout.py" $1 $f all 2>/dev/null
    pcbcraft check $n | grep -E '^(check|  (court|keep|clear))'
fi
[ "$2" = place ] && exit
pcbcraft route $n | grep -vE '^ *(round|stage|negotiate|optimize)' | tail -25
pcbcraft fill $n | tail -2
pcbcraft check $n --kicad | grep -vE 'probe|fiducial|marks'
