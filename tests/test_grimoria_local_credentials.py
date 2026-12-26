import base64
import json
import os
import shlex
import stat
import subprocess
import sys
from pathlib import Path

from hv5.grimoria_agent_auth import ActorAuthenticator


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "deploy" / "grimoria" / "local_credentials.py"


def assignments(path):
    result = {}
    for line in path.read_text().splitlines():
        if line.startswith("export "):
            key, value = shlex.split(line[7:])[0].split("=", 1)
            result[key] = value
    return result


def test_local_credential_bootstrap_is_private_and_mints_verifiable_one_use_tokens(tmp_path):
    env_file = tmp_path / "private" / "credentials.env"
    child_env = dict(os.environ, PYTHONPATH=str(ROOT))
    created = subprocess.run(
        [sys.executable, str(SCRIPT), "init", "--file", str(env_file),
         "--repository", "fufek/hyperversal-v"],
        check=True, capture_output=True, text=True, env=child_env,
    )
    assert "Created private local credential file" in created.stdout
    assert stat.S_IMODE(env_file.stat().st_mode) == 0o600
    values = assignments(env_file)
    agents = json.loads(values["GRIMORIA_AGENT_SECRETS_JSON"])
    humans = json.loads(values["GRIMORIA_HUMAN_SECRETS_JSON"])
    decode = lambda value: base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
    db = tmp_path / "auth.sqlite"
    authenticator = ActorAuthenticator(
        db, agent_secrets={key: decode(value) for key, value in agents.items()},
        human_secrets={key: decode(value) for key, value in humans.items()},
    )
    minted = subprocess.run(
        [sys.executable, str(SCRIPT), "token", "--file", str(env_file),
         "--role", "agent", "--actor-id", "agent:local-worker"],
        check=True, capture_output=True, text=True, env=child_env,
    ).stdout.strip()
    principal = authenticator.verify(minted, required_role="agent")
    assert principal.actor_id == "agent:local-worker"
    try:
        authenticator.verify(minted, required_role="agent")
    except ValueError as exc:
        assert "replay" in str(exc)
    else:
        raise AssertionError("one-use token was accepted twice")


def test_local_credential_bootstrap_refuses_to_overwrite(tmp_path):
    env_file = tmp_path / "credentials.env"
    env_file.write_text("keep-me")
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "init", "--file", str(env_file)],
        capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=str(ROOT)),
    )
    assert result.returncode != 0
    assert env_file.read_text() == "keep-me"
