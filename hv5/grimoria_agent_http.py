"""Minimal authenticated HTTP adapter for Grimoria's internal GRT service.

Bind to loopback by default. Put a TLS-authenticated reverse proxy in front
before allowing remote agent workers to connect. Never log Authorization headers.
"""
from __future__ import annotations

import ipaddress
import json
import os
import re
from typing import Any, Callable
from wsgiref.simple_server import make_server

from hv5.grimoria_agent_economy import GrimoriaAgentEconomy
from hv5.grimoria_agent_auth import (
    ActorAuthenticator,
    AuthenticationError,
    AuthenticatedGrimoriaAgentEconomy,
    EvidenceVerificationError,
    GitHubActionsEvidenceVerifier,
)

MAX_BODY_BYTES = 16_384


def build_service_from_environment(database: str | None = None) -> AuthenticatedGrimoriaAgentEconomy:
    """Construct the service from deployment secrets and explicit workflow allow-list."""
    try:
        workflows = json.loads(os.environ["GRIMORIA_ALLOWED_WORKFLOWS_JSON"])
        if not isinstance(workflows, dict) or not workflows:
            raise ValueError("workflow allow-list must be a non-empty JSON object")
        normalized: dict[str, set[int]] = {}
        for repository, ids in workflows.items():
            if not isinstance(repository, str) or not repository or not isinstance(ids, list) or not ids:
                raise ValueError("each repository must map to a non-empty list of workflow IDs")
            if any(isinstance(item, bool) or not isinstance(item, int) or item < 1 for item in ids):
                raise ValueError("workflow IDs must be positive integers")
            normalized[repository] = set(ids)
        github_token = os.environ["GRIMORIA_GITHUB_READ_TOKEN"]
        database = database or os.environ["GRIMORIA_DATABASE_PATH"]
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise RuntimeError("Grimoria runtime environment is incomplete or invalid") from exc
    authenticator = ActorAuthenticator.from_environment(database)
    economy = GrimoriaAgentEconomy(database)
    verifier = GitHubActionsEvidenceVerifier(
        token=github_token,
        allowed_workflows=normalized,
    )
    return AuthenticatedGrimoriaAgentEconomy(
        economy,
        authenticator=authenticator,
        ci_verifier=verifier,
        allowed_repositories=set(normalized),
    )


def create_app(service: AuthenticatedGrimoriaAgentEconomy) -> Callable:
    """Return a small WSGI application; actor identity comes only from bearer tokens."""

    def respond(start_response: Callable, status: str, payload: dict[str, Any]):
        body = json.dumps(payload, sort_keys=True).encode("utf-8")
        start_response(status, [
            ("Content-Type", "application/json; charset=utf-8"),
            ("Content-Length", str(len(body))),
            ("Cache-Control", "no-store"),
            ("X-Content-Type-Options", "nosniff"),
        ])
        return [body]

    def application(environ: dict, start_response: Callable):
        method = str(environ.get("REQUEST_METHOD", "GET")).upper()
        path = str(environ.get("PATH_INFO", ""))
        if method == "GET" and path == "/health":
            return respond(start_response, "200 OK", {"status": "ok"})
        token = str(environ.get("HTTP_AUTHORIZATION", ""))
        if not token.startswith("Bearer ") or not token[7:]:
            return respond(start_response, "401 Unauthorized", {"error": "bearer token required"})
        token = token[7:]

        try:
            if method == "GET" and path == "/v1/balances":
                return respond(start_response, "200 OK", {"balances": service.balances(token=token)})
            if method == "GET" and path == "/v1/agents/me/tasks":
                return respond(start_response, "200 OK", {"tasks": service.assigned_tasks(token=token)})

            if method != "POST":
                return respond(start_response, "405 Method Not Allowed", {"error": "method not allowed"})
            try:
                length = int(environ.get("CONTENT_LENGTH") or "0")
            except ValueError:
                return respond(start_response, "400 Bad Request", {"error": "invalid content length"})
            if length < 0 or length > MAX_BODY_BYTES:
                return respond(start_response, "413 Payload Too Large", {"error": "request body too large"})
            raw = environ["wsgi.input"].read(length)
            if len(raw) != length:
                return respond(start_response, "400 Bad Request", {"error": "incomplete request body"})
            try:
                payload = json.loads(raw or b"{}")
                if not isinstance(payload, dict):
                    raise ValueError("JSON request body must be an object")
            except (ValueError, json.JSONDecodeError):
                return respond(start_response, "400 Bad Request", {"error": "invalid JSON object"})

            if path == "/v1/tasks":
                service.create_task(
                    token=token,
                    task_id=payload["task_id"],
                    title=payload["title"],
                    repository=payload["repository"],
                    expected_commit=payload["expected_commit"],
                    instructions=payload.get("instructions", ""),
                )
                return respond(start_response, "201 Created", {"task_id": payload["task_id"]})

            match = re.fullmatch(r"/v1/tasks/([A-Za-z0-9_.:-]+)/assign", path)
            if match:
                service.assign_task(
                    token=token, task_id=match.group(1), agent_id=payload["agent_id"]
                )
                return respond(start_response, "200 OK", {"task_id": match.group(1), "status": "assigned"})

            match = re.fullmatch(r"/v1/tasks/([A-Za-z0-9_.:-]+)/submissions", path)
            if match:
                ci = service.submit_for_review(
                    token=token,
                    submission_id=payload["submission_id"],
                    task_id=match.group(1),
                    ci_run_id=payload["ci_run_id"],
                )
                return respond(start_response, "201 Created", {
                    "submission_id": payload["submission_id"],
                    "ci_run_id": ci.run_id,
                    "commit": ci.head_sha,
                    "ci": ci.conclusion,
                })

            match = re.fullmatch(r"/v1/submissions/([A-Za-z0-9_.:-]+)/review", path)
            if match:
                service.review_submission(
                    token=token,
                    submission_id=match.group(1),
                    decision=payload["decision"],
                    rationale=payload["rationale"],
                )
                return respond(start_response, "200 OK", {
                    "submission_id": match.group(1), "status": payload["decision"]
                })

            match = re.fullmatch(r"/v1/submissions/([A-Za-z0-9_.:-]+)/approve", path)
            if match:
                transaction_id = service.approve_reward(
                    token=token,
                    submission_id=match.group(1),
                    amount=payload["amount"],
                )
                return respond(start_response, "201 Created", {
                    "submission_id": match.group(1), "transaction_id": transaction_id
                })

            return respond(start_response, "404 Not Found", {"error": "route not found"})
        except AuthenticationError:
            return respond(start_response, "401 Unauthorized", {"error": "actor authentication failed"})
        except KeyError as exc:
            return respond(start_response, "400 Bad Request", {"error": f"missing field: {exc.args[0]}"})
        except (ValueError, TypeError, EvidenceVerificationError) as exc:
            return respond(start_response, "422 Unprocessable Entity", {"error": str(exc)})
        except Exception:
            # Never return exception internals, credentials, or environment values to clients.
            return respond(start_response, "500 Internal Server Error", {"error": "internal service error"})

    return application


def serve_from_environment() -> None:
    """Run a local-only development server; remote use requires a TLS proxy."""
    host = os.environ.get("GRIMORIA_BIND_HOST", "127.0.0.1")
    try:
        if not ipaddress.ip_address(host).is_loopback:
            raise RuntimeError("the built-in HTTP server must bind to loopback; use a TLS reverse proxy for remote agents")
    except ValueError as exc:
        raise RuntimeError("GRIMORIA_BIND_HOST must be a loopback IP address") from exc
    port = int(os.environ.get("GRIMORIA_PORT", "8765"))
    service = build_service_from_environment()
    with make_server(host, port, create_app(service)) as server:
        server.serve_forever()


if __name__ == "__main__":
    serve_from_environment()
