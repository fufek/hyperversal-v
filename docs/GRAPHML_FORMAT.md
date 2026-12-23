# GraphML Input Validation

The parser supports GraphML XML with or without the standard namespace, a single
graph element, node identifiers, edges, and numeric edge weights stored using
`attr.name="weight"` or the legacy key name `w`.

Undeclared data keys are accepted in compatibility mode with a warning; strict
validation rejects them. Ising validation optionally restricts weights to -1 and
+1. Duplicate nodes, duplicate edges (direction-aware), missing endpoints, malformed
XML, and non-finite weights are errors.

The validator reads but never modifies source datasets. It uses Python's standard
library XML parser and does not resolve external entities.
