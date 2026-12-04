#!/bin/sh
# Work on the studio (the Wayback Machine answers the studio better than a laptop):
#   tools/studio.sh sync      copy the code to ~/tmp/pmi-build on the studio
#   tools/studio.sh fetch     start the fetch in the background (resumable): log fetch.log
#   tools/studio.sh status    what is held and missing
#   tools/studio.sh build     build public/ (then the Pagefind index)
#   tools/studio.sh serve     preview public/ at http://localhost:8499/pmi/ through an ssh tunnel
set -e
HOST=${STUDIO:-studioj}
DIR='~/tmp/pmi-build'
case "$1" in
  sync)   rsync -a --exclude __pycache__ pmi/ "$HOST":tmp/pmi-build/pmi/ && rsync -a static/ "$HOST":tmp/pmi-build/static/ && rsync -a tools/serve.py "$HOST":tmp/pmi-build/tools/ ;;
  fetch)  ssh "$HOST" "cd $DIR && nohup ./.venv/bin/python -m pmi.fetch run > fetch.log 2>&1 < /dev/null &" ;;
  status) ssh "$HOST" "cd $DIR && ./.venv/bin/python -m pmi.fetch status && tail -3 fetch.log" ;;
  build)  ssh "$HOST" "cd $DIR && ./.venv/bin/python -m pmi.build" ;;
  serve)  ssh "$HOST" "cd $DIR && (nohup ./.venv/bin/python tools/serve.py 8499 > serve.log 2>&1 < /dev/null &)" ; ssh -f -N -L 8499:127.0.0.1:8499 "$HOST" ;;
  *) sed -n 2,8p "$0" ;;
esac
