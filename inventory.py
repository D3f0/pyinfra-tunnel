import os

targets = (
    [os.environ["TARGET_HOST"]],
    {
        "socks_port": int(os.environ["SOCKS_PORT"]),
        "ssh_host": os.environ["SSH_HOST"],
        "ping_host": os.environ["PING_HOST"],
        "check_interval": os.environ["CHECK_INTERVAL"],
        "ssh_user": os.environ["SSH_USER"],
        "tunnel_service": os.environ["TUNNEL_SERVICE"],
    },
)
