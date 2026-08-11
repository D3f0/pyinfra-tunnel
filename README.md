# pyinfra-tunnel

Deploy an SSH SOCKS proxy tunnel with automatic recovery via pyinfra.

## What it does

1. **SOCKS Proxy** (`socks-proxy.service`): Keeps an SSH tunnel running to the configured host
2. **Connectivity Check** (`socks-check.timer`): Periodically checks the configured host
3. **Auto-Recovery**: If the host is unreachable, restarts the configured tunnel service and re-establishes the SOCKS tunnel

## Installation

Install the published package with `pipx` or `uv`:

```bash
pipx install pyinfra-tunnel
# or
uv tool install pyinfra-tunnel
```

For local development:

```bash
uv sync
```

## Usage

Create a local inventory and environment configuration:

```bash
cp .envrc.sample .envrc
cp inventory.py.sample inventory.py
direnv allow
```

Set `TUNNEL_SERVICE` to the systemd service that restores the underlying tunnel. It can be any service; it is not limited to ZeroTier.

### Direct SSH target

Set `TARGET_HOST` to an SSH host alias or hostname defined in your SSH configuration:

```bash
export TARGET_HOST="gateway.example.com"
```

### Lima VM target

Set `TARGET_HOST` to your Lima instance's SSH alias. For the default `linux-vz` instance:

```bash
export TARGET_HOST="lima-linux-vz"
```

Run the deployment through the package CLI:

```bash
pyinfra-tunnel --inventory inventory.py
```

Additional arguments are passed to pyinfra, so dry runs and targeting options work as usual:

```bash
pyinfra-tunnel --inventory inventory.py --dry --limit @local
```

The equivalent direct pyinfra invocation during development is:

```bash
uv run pyinfra inventory.py src/pyinfra_tunnel/deploy.py
```

## Requirements

- A systemd-based target
- The service named by `TUNNEL_SERVICE` available on the target
- An SSH destination configured for `SSH_HOST`
- `ping` and `ss` available on the target

## Configuration

`.envrc` and `inventory.py` are local configuration files and should not contain package code or be published with deployment credentials. Copy the sample files and set:

| Variable | Description |
|---|---|
| `TARGET_HOST` | pyinfra target host, SSH alias, or Lima SSH alias |
| `SOCKS_PORT` | Local SOCKS proxy port |
| `SSH_HOST` | SSH destination used by the SOCKS proxy |
| `PING_HOST` | Host checked for tunnel connectivity |
| `CHECK_INTERVAL` | systemd timer interval, such as `5m` |
| `SSH_USER` | User running the SSH tunnel |
| `TUNNEL_SERVICE` | systemd service restarted when the tunnel path is unreachable |

## Units

| Unit | Type | Description |
|---|---|---|
| `socks-proxy.service` | Service | SSH SOCKS tunnel on the configured port |
| `socks-check.service` | Oneshot | Runs the connectivity check script |
| `socks-check.timer` | Timer | Triggers checks at the configured interval |

## Reviewing logs

The connectivity check intentionally logs only failures from its script. systemd still records each scheduled service start and stop; choose a longer `CHECK_INTERVAL` to reduce those routine entries. The sample uses `5m` (about 864 start/stop lifecycle entries per day); use a shorter interval only when faster recovery is required.

Inspect recent proxy and connectivity-check logs:

```bash
journalctl -u socks-proxy.service -u socks-check.service --since "1 hour ago"
```

Follow proxy and connectivity-check output live:

```bash
journalctl -fu socks-proxy.service -u socks-check.service
```

Review timer scheduling and recent executions:

```bash
systemctl list-timers socks-check.timer
journalctl -u socks-check.timer --since today
```

## Building

Build a wheel and source distribution:

```bash
uv build
```

Test the installed command:

```bash
uv tool install dist/*.whl
pyinfra-tunnel --help
```
