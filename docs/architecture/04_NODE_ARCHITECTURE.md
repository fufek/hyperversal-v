# HTA-1 Autonomous Node Architecture

## Responsibilities
A node is an independently identifiable runtime with local policy enforcement, resource controls, durable state and optional network connectivity. It may be a research worker, storage replica, coordinator, simulator or compute worker; it is not necessarily an AI model.

## Node manifest
Required fields: schema version; globally unique node ID; node type; software/protocol versions; public-key or certificate reference; declared capabilities; resource ceilings; operator/deployment reference; trust and operational state; policy bundle version; creation and renewal metadata.

Capabilities in a manifest are claims, not proof. Sensitive capabilities require separate conformance or attestation evidence.

## Independent state dimensions
Operational state: STOPPED, STARTING, READY, DEGRADED, DRAINING, STOPPING, FAILED.

Trust state: QUARANTINED, VERIFIED, TRUSTED_LIMITED, TRUSTED, REVOKED.

A trusted node may be STOPPED. A quarantined node may run only in a sealed validation sandbox.

## Lifecycle
1. Provision identity without operational privileges.
2. Start STOPPED/QUARANTINED.
3. Validate software provenance, manifest, policy and resource envelope.
4. Run conformance checks in isolation.
5. Grant narrowly scoped TRUSTED_LIMITED status through authorized approval.
6. Admit bounded tasks locally.
7. Monitor resource use, policy decisions and integrity.
8. Drain, stop, revoke or quarantine on trigger.
9. Preserve evidence and audit during shutdown.

## Isolation
Research workloads run in a separate process/container/VM boundary appropriate to deployment. Agents receive no host credentials, unrestricted filesystem access, arbitrary network access or control of policy enforcement.

## Required interfaces
get_manifest; get_status; submit_task; get_artifact; receive_message; evaluate_policy; shutdown. All require typed schemas, bounded inputs and audit records.

## Replication
Replication is a provisioning proposal, not an autonomous side effect. A replication manifest declares source version, target environment, resource budget, trust bootstrap and operator approval. New replicas start STOPPED/QUARANTINED and receive no source secrets. Activation is a separate approved operation.
