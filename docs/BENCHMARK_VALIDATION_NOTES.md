# Benchmark validation notes

The first CI pass exposed a test assertion mismatch between Python tuple values and their JSON list representation. The report test now compares JSON-normalized values. Candidate promotion uses a minimum improvement of 1e-9 to avoid treating floating-point noise as a meaningful gain. A fresh full CI run is required before this branch is considered validated.
