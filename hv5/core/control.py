"""Owner-authorized, durable STOP latch for local HYPERVERSAL workers.

The control state is deliberately fail-closed: a missing or malformed state blocks
new work. STOP is persisted atomically and is never cleared by process startup.
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import secrets
import sys
import tempfile
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

DEFAULT_CONTROL_ROOT = Path(".hyperversal") / "control"
ENV_TOKEN = "HV5_OWNER_TOKEN"


class ControlError(RuntimeError):
    """Base error for owner-control failures."""


class StopActive(ControlError):
    """Raised when a task attempts to run while the owner STOP latch is active."""


class OwnerAuthorizationError(ControlError):
    """Raised when a privileged control operation lacks the owner token."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class OwnerControl:
    """File-backed owner control plane for one local runtime.

    Bootstrap creates a random owner token and starts in STOPPED state. The token
    is stored only as a SHA-256 digest; callers supply it through HV5_OWNER_TOKEN.
    The local filesystem must be private to the owner.
    """

    def __init__(self, root: str | Path = DEFAULT_CONTROL_ROOT) -> None:
        self.root = Path(root)
        self.state_path = self.root / "state.json"
        self.token_path = self.root / "owner-token.sha256"
        self.audit_path = self.root / "audit.jsonl"
        self.lock_path = self.root / ".control.lock"

    @contextmanager
    def _locked(self) -> Iterator[None]:
        self.root.mkdir(parents=True, exist_ok=True)
        handle = self.lock_path.open("a+b")
        try:
            if os.name == "nt":
                import msvcrt
                handle.seek(0)
                if handle.read(1) == b"":
                    handle.write(b"0")
                    handle.flush()
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            yield
        finally:
            if os.name == "nt":
                import msvcrt
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
            handle.close()

    def _write_atomic(self, path: Path, content: str, *, mode: int = 0o600) -> None:
        fd, name = tempfile.mkstemp(prefix=".hv5-control-", dir=self.root)
        try:
            if os.name != "nt":
                os.fchmod(fd, mode)
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(name, path)
        except Exception:
            try:
                os.unlink(name)
            except FileNotFoundError:
                pass
            raise

    def _append_audit(self, event: dict) -> None:
        payload = json.dumps(event, sort_keys=True, allow_nan=False) + "\n"
        fd = os.open(self.audit_path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        try:
            with os.fdopen(fd, "a", encoding="utf-8") as stream:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
        finally:
            pass

    def _read_state(self) -> dict:
        try:
            state = json.loads(self.state_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise StopActive("control state unavailable or invalid; refusing to run") from exc
        if not isinstance(state, dict) or state.get("status") not in {"RUNNING", "STOPPED"}:
            raise StopActive("control state invalid; refusing to run")
        return state

    def bootstrap(self) -> str:
        """Create control credentials once. Initial state is STOPPED."""
        with self._locked():
            if self.state_path.exists() or self.token_path.exists():
                raise ControlError("control plane already initialized; refusing to replace owner credentials")
            token = secrets.token_urlsafe(32)
            digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
            self._write_atomic(self.token_path, digest + "\n")
            state = {"schema_version": "1.0", "status": "STOPPED", "updated_at": _now(),
                     "reason": "initial_safe_state", "generation": 0}
            self._write_atomic(self.state_path, json.dumps(state, sort_keys=True) + "\n")
            self._append_audit({"timestamp": _now(), "actor": "bootstrap", "action": "initialized",
                                "status": "STOPPED"})
            return token

    def _authorize(self, token: str | None) -> None:
        if not token:
            raise OwnerAuthorizationError(f"set {ENV_TOKEN} to the owner token")
        try:
            expected = self.token_path.read_text(encoding="utf-8").strip()
        except OSError as exc:
            raise OwnerAuthorizationError("owner credential unavailable") from exc
        supplied = hashlib.sha256(token.encode("utf-8")).hexdigest()
        if not hmac.compare_digest(expected, supplied):
            raise OwnerAuthorizationError("invalid owner token")

    def status(self) -> dict:
        state = self._read_state()
        state["control_available"] = True
        return state

    def assert_running(self) -> None:
        state = self._read_state()
        if state["status"] != "RUNNING":
            raise StopActive("owner STOP is active; no new research work may start")

    def transition(self, status: str, *, token: str | None, reason: str) -> dict:
        if status not in {"RUNNING", "STOPPED"}:
            raise ValueError("status must be RUNNING or STOPPED")
        if not isinstance(reason, str) or not reason.strip() or len(reason) > 500:
            raise ValueError("reason must contain 1-500 characters")
        with self._locked():
            self._authorize(token)
            old = self._read_state()
            new = {"schema_version": "1.0", "status": status, "updated_at": _now(),
                   "reason": reason.strip(), "generation": int(old.get("generation", 0)) + 1}
            self._write_atomic(self.state_path, json.dumps(new, sort_keys=True) + "\n")
            self._append_audit({"timestamp": new["updated_at"], "actor": "owner",
                                "action": "control_transition", "from": old["status"],
                                "to": status, "generation": new["generation"],
                                "reason": reason.strip()})
            return new


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Owner-only HYPERVERSAL runtime STOP control.")
    parser.add_argument("--root", type=Path, default=DEFAULT_CONTROL_ROOT)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init", help="initialize once; prints the owner token exactly once")
    sub.add_parser("status", help="show current control latch")
    stop = sub.add_parser("stop", help="latch STOP and block future work")
    stop.add_argument("--reason", default="owner_requested_stop")
    resume = sub.add_parser("resume", help="owner-authorized resume")
    resume.add_argument("--reason", default="owner_authorized_resume")
    args = parser.parse_args(argv)
    control = OwnerControl(args.root)
    try:
        if args.command == "init":
            token = control.bootstrap()
            print(json.dumps({"initialized": True, "status": "STOPPED",
                              "owner_token": token,
                              "instruction": f"Store securely and set {ENV_TOKEN}; token will not be shown again."}, indent=2))
        elif args.command == "status":
            print(json.dumps(control.status(), indent=2))
        else:
            state = control.transition("STOPPED" if args.command == "stop" else "RUNNING",
                                       token=os.environ.get(ENV_TOKEN), reason=args.reason)
            print(json.dumps(state, indent=2))
        return 0
    except (OSError, ValueError, ControlError) as exc:
        print(f"hv5-control: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
