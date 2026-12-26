# Grimoria knowledge and discovery layer

This experiment moves Grimoria beyond graph optimization toward an auditable
research workflow.

## Capabilities
- Ingest local UTF-8 TXT, Markdown, CSV, JSON, and GraphML source files.
- Preserve exact source text and SHA-256 digest.
- Store claims separately from source material.
- Link claims to explicit supporting or refuting evidence.
- Detect claims with no evidence and claims with conflicting evidence.
- Generate bounded research questions, proposals, and experiment records through
  caller-supplied researcher/investigator callbacks.
- Preserve inconclusive results and limitations rather than treating them as support.

## Minimal use
Create a `KnowledgeGraph`, call `ingest_file`, explicitly add reviewed `Claim`
objects, then call `run_discovery_cycle` with application-supplied callbacks.
Export the graph with `graph.export()`.

## Epistemic boundaries
Ingestion does not mean comprehension or verification. The system does not
automatically extract claims from prose, rank source credibility, browse the
internet, prove theorems, or execute generated code. A callback may use approved
research tools, but its provenance and independence must be assessed separately.
The graph is currently in-memory; persistence, signed provenance, deduplication
across documents, citation resolution, and independent replication are future work.

An experiment result is evidence with recorded limitations, not a discovery by
itself. Contradictory results remain visible and should trigger further tests.
