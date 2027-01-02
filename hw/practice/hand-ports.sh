#!/bin/sh
# The port board: the NFC coil's two wires drawn by hand, before the router: short, on the front, no via. Places as in circuits.py.
n=pocketcraft-ports
pcbcraft copper $n --open-ok --track "F.Cu:0.3:/COIL2:31.06,130.4;34.0,130.4;35.61,128.79;35.61,127.75" \
 --track "F.Cu:0.3:/COIL1:31.06,134.4;32.2,134.4;35.2,131.4;37.1,131.4;38.11,130.39;38.11,127.75" -m "NFC coil's wires by hand" 2>&1 | tail -4 | cut -c1-250
pcbcraft lock $n --net /COIL1 --net /COIL2
