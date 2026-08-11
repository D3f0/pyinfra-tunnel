from io import StringIO

from pyinfra import host
from pyinfra.operations import files, systemd
from pyinfra.operations.util import any_changed


tunnel = host.data

# --- Add proxy host to /etc/hosts ---
files.line(
    name="Add proxy host to /etc/hosts",
    path="/etc/hosts",
    line=f"{tunnel.ping_host} {tunnel.ssh_host}",
    _sudo=True,
)

# --- SOCKS Proxy Service ---
# Uses ExecStartPost to verify the port is actually listening before systemd considers it "started"
socks_proxy_unit_content = f"""[Unit]
Description=SSH SOCKS Proxy to {tunnel.ssh_host}
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User={tunnel.ssh_user}
ExecStart=/usr/bin/ssh -N -D localhost:{tunnel.socks_port} {tunnel.ssh_host}
ExecStartPost=/bin/sh -c 'until ss -tln | grep -q :{tunnel.socks_port}; do sleep 1; done'
Restart=always
RestartSec=10

[Install]
WantedBy=default.target
"""

socks_proxy_unit = files.put(
    name="Create socks-proxy.service unit",
    src=StringIO(socks_proxy_unit_content),
    dest="/etc/systemd/system/socks-proxy.service",
    mode="644",
    _sudo=True,
)

systemd.daemon_reload(
    name="Reload systemd after socks-proxy",
    _if=any_changed(socks_proxy_unit),
    _sudo=True,
)
systemd.service(
    name="Enable and start socks-proxy",
    service="socks-proxy.service",
    running=True,
    enabled=True,
    _sudo=True,
)

# --- Connectivity Check Script ---
# Pings the SSH host; if unreachable, restarts the configured tunnel service.
check_script = f"""#!/bin/bash
set -euo pipefail

# Check 1: Can we reach the host at all?
if ! ping -c 3 -W 5 {tunnel.ping_host} >/dev/null 2>&1; then
    echo "$(date): {tunnel.ping_host} unreachable, restarting {tunnel.tunnel_service}"
    systemctl restart {tunnel.tunnel_service}
    sleep 15
    systemctl restart socks-proxy.service
    exit 0
fi

# Check 2: Is the SOCKS port actually listening?
if ! ss -tln | grep -q :{tunnel.socks_port}; then
    echo "$(date): SOCKS port {tunnel.socks_port} not listening, restarting socks-proxy"
    systemctl restart socks-proxy.service
fi
"""

files.put(
    name="Create connectivity check script",
    src=StringIO(check_script),
    dest="/usr/local/bin/socks-check.sh",
    mode="755",
    _sudo=True,
)

# --- Check Service ---
check_service_unit_content = """[Unit]
Description=Check SOCKS proxy connectivity and restart the tunnel service if needed

[Service]
Type=oneshot
ExecStart=/usr/local/bin/socks-check.sh
StandardOutput=null
StandardError=journal
"""

check_service_unit = files.put(
    name="Create socks-check.service unit",
    src=StringIO(check_service_unit_content),
    dest="/etc/systemd/system/socks-check.service",
    mode="644",
    _sudo=True,
)

# --- Check Timer ---
check_timer_unit_content = f"""[Unit]
Description=Periodic SOCKS proxy connectivity check

[Timer]
OnBootSec=60
OnUnitActiveSec={tunnel.check_interval}
AccuracySec=1min

[Install]
WantedBy=timers.target
"""

check_timer_unit = files.put(
    name="Create socks-check.timer unit",
    src=StringIO(check_timer_unit_content),
    dest="/etc/systemd/system/socks-check.timer",
    mode="644",
    _sudo=True,
)

systemd.daemon_reload(
    name="Reload systemd after check units",
    _if=any_changed(check_service_unit, check_timer_unit),
    _sudo=True,
)
systemd.service(
    name="Enable and start socks-check.timer",
    service="socks-check.timer",
    running=True,
    enabled=True,
    _sudo=True,
)
systemd.service(
    name="Restart socks-check.timer after timer update",
    service="socks-check.timer",
    restarted=True,
    _if=any_changed(check_timer_unit),
    _sudo=True,
)
