#!/bin/bash
# PV Network | public preview. Core release signatures are verified separately.
set -euo pipefail
export PATH=/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C.UTF-8
umask 077
main() {
    printf '\n   پیوی نتورک   ·   PV NETWORK\n   نصب پنل لینوکس    /    Linux panel setup\n\n'
    if (( EUID != 0 )); then echo 'Run with sudo bash / دسترسی ریشه لازم است.' >&2; return 1; fi
    if [[ $(uname -m) != x86_64 || ! -d /run/systemd/system || ! -f /sys/fs/cgroup/cgroup.controllers ]]; then
        echo 'Requires Linux x86_64, systemd and cgroup v2.' >&2; return 1
    fi
    for cmd in curl sha256sum mktemp systemctl; do command -v "$cmd" >/dev/null || return 1; done
    printf '  [۱/۴] بررسی بسته و پیش‌نیازها    /    Verify package\n'
    work=$(mktemp -d /tmp/pvnetwork-install.XXXXXXXX)
    trap 'rm -f -- "$work/panel.zip" "$work/apt-plan"; rmdir -- "$work"' EXIT
    curl -q --proto '=https' --proto-redir '=https' --tlsv1.2 --fail --silent --show-error --location \
        --max-time 90 --max-filesize 1048576 \
        'https://raw.githubusercontent.com/DashSaman/PVN-amirrezagol/lab/dual-relay-management/pvnt/easy-panel/portable/panel.zip' \
        -o "$work/panel.zip"
    printf '%s  %s\n' '4dfafc0197f67b827f46c1be6ef6b506a0c44869190b0bae837b47eac24ce3d3' "$work/panel.zip" | sha256sum --check --status || {
        printf 'Package checksum mismatch. Installation stopped.\n' >&2; return 1;
    }
    if ! /usr/bin/python3 -I -B -c 'import cryptography,bcrypt,_cffi_backend' 2>/dev/null || ! command -v ss >/dev/null || ! command -v ip >/dev/null; then
        if ! command -v apt-get >/dev/null; then
            echo 'Install Python 3, cryptography, bcrypt, cffi, iproute2 and ca-certificates.' >&2; return 1
        fi
        printf '  Installing missing OS dependencies only. No package upgrades.\n'
        export DEBIAN_FRONTEND=noninteractive NEEDRESTART_MODE=l
        apt-get -qq update
        packages=(python3 python3-cryptography python3-bcrypt python3-cffi-backend iproute2 ca-certificates)
        apt-get -s --no-install-recommends --no-remove --no-upgrade install "${packages[@]}" >"$work/apt-plan"
        if grep -Eq '^Remv |^Inst [^ ]+ \[' "$work/apt-plan"; then
            rm -f -- "$work/apt-plan"
            printf 'Package upgrades would be required. Aborting safely.\n' >&2; return 1
        fi
        rm -f -- "$work/apt-plan"
        apt-get -q -y --no-install-recommends --no-remove --no-upgrade install "${packages[@]}"
    fi
    /usr/bin/python3 -I -B "$work/panel.zip"
}
main "$@"
