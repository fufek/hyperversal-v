# Signed checkpoint prototype: threat report

Evidence baseline: commit fe1f671df1cfcbc76d46b440f51895f6657616c3c6b7d161a53431986c03700e, dedicated Actions run 52278788099. Four Python versions 3.10–3.13, 18 tests each, all successful. General Python CI run 52278788046 also successful.

## Corrected defects

- Recovery of a visible candidate after an uncertain rename did not previously reestablish directory durability. The corrected branch fsyncs the parent directory and fails on error. Test injects fsync failure; not a physical power-loss experiment.
- Fractional UTC timestamp regex erroneously escaped the decimal separator. Corrected and tested with fractional timestamps.
- Two new interoperability fixtures encoded literal escape text instead of the intended message bytes and Unicode characters. Corrected fixtures; RFC 8032 vector 2 and RFC 8785 Unicode ordering passed in the baseline run.

## Tested protections

- Independent spawned writer processes compete for the same predecessor; one commit, one rejection.
- Process termination before rename and after rename/before directory fsync; restart reconciliation succeeds from observed old/new state.
- Restored old active witness with missing remote candidate fails closed.
- Official RFC 8032 vectors 1 and 2, negative signature verification, RFC 8785 numeric and Unicode ordering examples, strict envelope parsing.

## Residual limitations

- No physical power loss, kernel panic, storage device fault or filesystem crash recovery was tested. POSIX semantics and local filesystem assumptions apply.
- Advisory flock requires cooperating writers, stable lock file and trusted directory. No hostile local user or distributed filesystem testing.
- Local active and offline witnesses are only useful when independently protected; simultaneous rollback of both plus remote history cannot be detected by these witnesses.
- GitHub administrators can delete data or deny access; signatures do not guarantee availability, completeness without a retained witness, or trusted time.
- Private-key compromise, endpoint compromise, and dishonest signing remain out of scope.
- JCS/Ed25519 coverage is selected vectors, not exhaustive interoperability, fuzzing or independent implementation comparison.
- Recovery accepts a mapping supplied as independently verified remote history; the prototype does not enforce that provenance at its API boundary. Integration must bind verified history to session and key and prevent caller-supplied fabricated maps.
- Direct durable_witness.write is single-writer only; concurrent callers must use witness_recovery.advance or recover under the same lock.
- No production integration, migration, key deployment or modification of existing Grimoria memory.

## Decision

Experimental evidence supports the tested cases only. Keep integration blocked pending independent cryptographic interoperability testing, filesystem fault testing and review of the verified-history API boundary.
