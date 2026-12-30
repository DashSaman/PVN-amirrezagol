#!/bin/bash
# Disposable Linux lab only. No external traffic or package installation.
set -euo pipefail
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
[[ $EUID -eq 0 && $# == 2 ]] || { echo "Usage on a disposable test host: sudo bash lab-carriers.sh PANEL_DIR VERIFIED_BIN_DIR"; exit 2; }
panel=$(realpath -e -- "$1")
bins=$(realpath -e -- "$2")
here=$(dirname -- "$(realpath -e -- "$0")")
for bin in frpc frps backhaul xray; do
    [[ -f "$bins/$bin" && -x "$bins/$bin" && ! -L "$bins/$bin" ]] || exit 3
done
# Network namespace and host checks precede privilege drop. Keep the PID
# namespace so all children die even on a timeout or interrupted invocation.
timeout --kill-after=4s 95s unshare -n -p -f --kill-child -- /bin/bash -ec '
    export PVN_INIT_NET=$(stat -Lc %i /proc/1/ns/net)
    ip link set lo up
    exec setpriv --reuid=65534 --regid=65534 --clear-groups --no-new-privs \
      /usr/bin/python3 -I -B "$1" "$2" "$3"
' sh "$here/test_carriers.py" "$panel" "$bins"
timeout --kill-after=4s 85s unshare -n -f --kill-child -- /usr/bin/python3 -I -B \
  "$here/test_gre.py" "$panel" "$bins"
