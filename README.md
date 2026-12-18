# Contract Diff

A small Python CLI that catches a few breaking API changes before a pull request ships. It compares OpenAPI 3 JSON documents from disk. No dependencies or network calls.

Run with Python 3.9 or newer:

    python contract_diff.py examples/before.json examples/after.json
    python -m unittest -v

The example reports that GET /ping removed its documented 200 response. Exit codes: 0 means no checked changes, 1 means at least one report, and 2 means the inputs couldn't be read or compared.

Checks: removed operations, newly required inline path/operation parameters, newly required inline request bodies, and removed explicit 2xx responses (unless a 2XX range covers them). Operations can override inherited parameters.

This is a small rule set, not an OpenAPI validator or compatibility proof. It does not resolve references, parse YAML, compare schema details (types, enums, properties), or check security schemes. Use bundled JSON when possible.
