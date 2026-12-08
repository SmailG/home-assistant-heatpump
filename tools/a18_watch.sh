#!/bin/bash
# Band 04 initial opening (A18, DP 122[1]) instance of param_watch.sh. Usage as before: a18_watch.sh HOURS [REVERT_STORED] | selftest | replay | history.
# The copy running on the Odroid since 12-08 11:10 carries this logic inline (git 103842e); do not overwrite it while it runs (bash reads a script as it goes).
HERE=$(cd "$(dirname "$0")" && pwd)
exec env LABEL=A18 "$HERE/param_watch.sh" parameter_group_5 1 "${2:-100}" "${1:-12}"
