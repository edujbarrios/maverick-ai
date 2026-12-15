# Security policy

Development alpha; report suspected vulnerabilities privately through GitHub's
private vulnerability reporting if enabled, or contact the maintainer via
their GitHub profile to arrange a private channel. Do not post secrets,
private evidence or exploit payloads publicly.

Native mode performs no model network calls. External mode sends evidence to
the configured endpoint at every stage; obtain authorization. Inputs and
model outputs are untrusted; no commands are executed from them. Prompt
separation and output validation mitigate but do not prevent prompt injection.
Local session files contain raw text, paths and outputs; use a private
workspace, restrict access and delete files after use. Fingerprints detect
accidental evidence changes, not malicious tampering. Exclusive sidecar locks
reject concurrent cooperating session writers; use only trusted workspaces.
A crashed writer can leave a stale lock; see the usage guide. The local MCP
and CLI are not sandboxes. Do not feed them untrusted filesystem paths.
Do not run the optional MCP server remotely; it can access local paths that
the host supplies. Apply host sandboxing and least privilege.
