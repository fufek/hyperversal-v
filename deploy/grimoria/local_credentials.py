"""Create local-only Grimoria credentials and one-use action tokens.

This helper is for a single-machine prototype. It deliberately keeps the
agent and human secrets in one mode-0600 file, which is not production-grade
separation. Never commit that file or paste tokens into issue/PR text.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import secrets
import shlex
import stat
from pathlib import Path

from hv5.grimoria_agent_auth import issue_actor_token


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _load_env(path: Path) -> dict[str, str]:
    values = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if not line.startswith("export "):
            raise ValueError("invalid local credential file format")
        parts = shlex.split(line[len("export "):], posix=True)
        if len(parts) != 1 or "=" not in parts[0]:
            raise ValueError("invalid local credential assignment")
        key, value = parts[0].split("=", 1)
        values[key] = value
    return values


def init(path: Path, repository: str) -> None:
    path = path.expanduser()
    if path.exists():
        raise SystemExit(f"Refusing to overwrite existing credential file: {path}")
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        path.parent.chmod(0o700)
    except OSError:
        pass
    agent_id = "agent:local-worker"
    human_id = "local-operator"
    agents = {agent_id: _b64(secrets.token_bytes(32))}
    humans = {human_id: _b64(secrets.token_bytes(32))}
    lines = [
        "# Local Grimoria prototype credentials. Keep this file private.",
        "export GRIMORIA_AGENT_SECRETS_JSON=" + shlex.quote(json.dumps(agents, separators=(",", ":"))),
        "export GRIMORIA_HUMAN_SECRETS_JSON=" + shlex.quote(json.dumps(humans, separators=(",", ":"))),
        "export GRIMORIA_ALLOWED_REPOSITORIES_JSON=" + shlex.quote(json.dumps([repository])),
    ]
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    fd = os.open(path, flags, stat.S_IRUSR | stat.S_IWUSR)
    with os.fdopen(fd, "w", encoding="utf-8") as stream:
        stream.write("\n".join(lines) + "\n")
        stream.flush()
        os.fsync(stream.fileno())
    path.chmod(0o600)
    print(f"Created private local credential file: {path}")
    print(f"Load it with: source {shlex.quote(str(path))}")
    print("Agent identity: agent:local-worker")
    print("Human identity: local-operator")


def token(path: Path, role: str, actor_id: str) -> None:
    values = _load_env(path.expanduser())
    agent_data = json.loads(values["GRIMORIA_AGENT_SECRETS_JSON"])
    human_data = json.loads(values["GRIMORIA_HUMAN_SECRETS_JSON"])
    registry = agent_data if role == "agent" else human_data
    encoded = registry.get(actor_id)
    if not encoded:
        raise SystemExit("Actor is not registered for the requested role")
    secret = base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4))
    issued = issue_actor_token(
        actor_id=actor_id, role=role, secret=secret,
        nonce=secrets.token_urlsafe(24),
    )
    print(issued)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    create = sub.add_parser("init")
    create.add_argument("--file", default="~/.config/grimoria/credentials.env")
    create.add_argument("--repository", default="fufek/hyperversal-v")
    create_token = sub.add_parser("token")
    create_token.add_argument("--file", default="~/.config/grimoria/credentials.env")
    create_token.add_argument("--role", choices=("agent", "human_approver"), required=True)
    create_token.add_argument("--actor-id", required=True)
    args = parser.parse_args()
    if args.command == "init":
        init(Path(args.file), args.repository)
    else:
        token(Path(args.file), args.role, args.actor_id)


if __name__ == "__main__":
    main()
