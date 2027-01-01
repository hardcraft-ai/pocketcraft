#!/bin/sh
# The main board: the charger's loop and the USB pair drawn by hand, before the router. Places as in circuits.py.
pcbcraft copper pocketcraft-main --open-ok --track "F.Cu:0.28:/BQ_SW:47.25,131.45;47.25,130.9;47.75,130.9;47.75,131.45" --track "F.Cu:0.8:/BQ_SW:47.5,130.9;47.5,129.2;47.0,128.5" --track "F.Cu:0.28:VSYS:48.475,133.7;48.475,133.2;49.2,133.2;49.2,132.4;49.6,131.9;50.0,131.775" --track "F.Cu:0.3:/BQ_SW:45.72,129.85;45.9,129.2;46.6,128.5" \
 --track "F.Cu:0.127:/BQ_BTST:46.83,131.45;46.83,130.1;46.68,129.85" --track "F.Cu:0.28:/PMID:45.75,131.45;45.75,130.65;45.65,130.55" --track "F.Cu:0.5:/PMID:45.65,130.55;45.1,130.55;44.6,130.05;44.6,128.45" \
 --track "F.Cu:0.2:/BQ_REGN:46.25,131.45;46.25,130.95;46.25,130.7" --via "/BQ_REGN:46.25,130.7:0.4/0.2" \
 --track "F.Cu:0.143:/PWR_DP:37.2,132.04;37.2,133.45;37.5,133.75;42.5,133.75;43.6,132.7;44.525,132.7" \
 --track "F.Cu:0.143:/PWR_DM:36.8,132.04;36.8,133.5;37.39,134.09;42.64,134.09;43.58,133.2;44.525,133.2" -m "charger loop and USB pair by hand" 2>&1 | tail -8 | cut -c1-250
pcbcraft lock pocketcraft-main --net /PWR_DP --net /PWR_DM --net /BQ_SW --net /BQ_BTST --net /PMID --net /BQ_REGN --net VSYS
