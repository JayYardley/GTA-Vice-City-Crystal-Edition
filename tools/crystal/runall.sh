#!/bin/sh
# usage: runall.sh xbe  -> one line per suite
mkdir -p logs
for t in test_*.py; do
  n=${t%.py}
  timeout 900 python3 $t "$1" > logs/$n.log 2>&1
  echo "$n $? $(tail -1 logs/$n.log | cut -c1-150)"
done
