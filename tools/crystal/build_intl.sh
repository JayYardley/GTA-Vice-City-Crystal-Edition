#!/bin/bash
# PAL/JPN builds:  build_intl.sh <crystal-1.0.xbe> <outdir> [name...]   (stock XBEs in intl/<name>.xbe)
cd /tmp/w
IN=$1; OUT=$2; shift 2; mkdir -p $OUT intl/al
NAMES=${*:-4E4D7ADC DB3DA117 2D7CAFEF 17401073 27A5FAA4 DD14F681}
one() {
  n=$1
  [ -f intl/al/$n.pkl ]    || (cd intl && python3 align.py /tmp/w/intl/$n.xbe al/$n.pkl > al/$n.log)
  [ -f intl/al/$n.11.pkl ] || (cd intl && python3 align11.py /tmp/w/intl/$n.xbe al/$n.11.pkl > al/$n.11.log)
  export TARGET=/tmp/w/intl/$n.xbe ALIGN=/tmp/w/intl/al/$n.pkl AMAP=/tmp/w/intl/al/$n.amap AMAP11=/tmp/w/intl/al/$n.amap11
  [ -f $AMAP ]   || python3 port/amap.py > intl/al/$n.amap.log
  [ -f $AMAP11 ] || TARGET=/tmp/w/intl/$n.xbe ALIGN=/tmp/w/intl/al/$n.11.pkl AMAP=$AMAP11 python3 intl/amap11.py > intl/al/$n.amap11.log
  python3 port/build11.py $IN $OUT/$n.xbe > intl/al/$n.build.log 2>&1
  echo "$n: $(tail -1 intl/al/$n.build.log | cut -c1-600)"
}
for n in $NAMES; do one $n & while [ $(jobs -r | wc -l) -ge 2 ]; do wait -n; done; done; wait
