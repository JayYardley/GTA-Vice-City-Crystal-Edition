#!/bin/sh
# run_all.sh <crystal-1.0.xbe> <crystal-1.1.xbe>
cd /tmp/w
for t in p73 p78menu p79 p80 p81 p82 p83 p84 p85 p86 p86b p88 p89 p90 p91 p91ots; do
  f=test_$t.py
  r10=$(timeout 900 python3 $f $1 2>&1 | tail -1 | cut -c1-90)
  [ $t = p86 ] && f=p86_11.py
  r11=$(timeout 900 python3 port/run11.py $f $2 2>&1 | tail -1 | cut -c1-90)
  echo "$t | $r10 | $r11"
done
