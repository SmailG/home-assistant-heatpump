#!/bin/bash
# Band 04 initial opening (A18, DP 122[1]; reverts to 100 stored = 200 steps, its value before 160) instance of param_watch.sh, on the Odroid: LOCAL=1 a18_watch.sh arm HOURS | selftest | replay | history
HERE=$(cd "$(dirname "$0")" && pwd)
exec env LABEL=A18 bash "$HERE/param_watch.sh" parameter_group_5 1 100 "$@"
