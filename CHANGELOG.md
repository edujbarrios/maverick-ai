# Changelog

## 0.1.1 — fixes and simpler installation

- Simplify README installation to `pip install maverick-ai`; move source setup to the usage guide.
- Reject duplicate JSON keys, non-finite constants, excessive nesting and invalid Unicode.
- Prevent non-regular text-file reads; accept UTF-8 BOM and enforce input count before opening files.
- Keep CLI JSON ASCII-safe for terminals with legacy encodings.
- Reject malformed and refused provider responses; validate timeout types and correct optional-extra installation hints.
- Validate native session and MCP evidence records and add regression tests.

## 0.1.0 — initial alpha

- Four-role multimodal cognitive loop with configurable backends.
- Local native sessions, input fingerprints and structured stage output.
- Bundled agent skill and explicit workspace installer.
- Decoded-image validation, input/output limits and optional local MCP.
- Editable and distribution-build CI; offline tests and opt-in benchmark runner.
- Offline capability discovery and JSON Schema commands for agents.
- Atomic bounded session writes, exclusive writer locks and stricter provider completion checks.
- Repeated benchmark trials and aggregate metrics; expanded offline cases.
- Cross-platform CI and dependency vulnerability audit.
- Initial distribution prepared for PyPI via Trusted Publishing.
