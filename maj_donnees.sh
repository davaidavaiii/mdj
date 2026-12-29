#!/bin/sh
# Télécharge résultats, cotes et prochains matchs depuis football-data.co.uk
cd "$(dirname "$0")" && mkdir -p fdco data && cd fdco || exit 1
B=https://football-data.co.uk
{ for s in 2223 2324 2425 2526 2627; do for l in F1 E0 SP1 D1 I1 F2 E1 SP2 D2 I2 N1 P1 B1 T1 G1 SC0; do
  # les saisons terminées ne changent plus : on ne les reprend pas
  [ "$s" != 2627 ] && [ -s "${s}_$l.csv" ] || echo "${s}_$l.csv $B/mmz4281/$s/$l.csv"
done; done; echo "fixtures.csv $B/fixtures.csv"
  for l in fr.1 en.1 es.1 de.1 it.1 en.2 nl.1 pt.1; do echo "../data/2026-27_$l.json https://raw.githubusercontent.com/openfootball/football.json/master/2026-27/$l.json"; done; } |
xargs -P 4 -L1 sh -c 'curl -sS -L -f -m 30 --retry 2 -o "$0.tmp" "$1" && mv "$0.tmp" "$0" || { echo "échec : $0"; exit 1; }'
