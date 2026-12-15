# MAVERICK AI for Claude Code

See @AGENTS.md for repository conventions and [the portable agent skill](skills/maverick-ai/SKILL.md) for invocation.

Use the native JSON stage handoff for evidence-grounded image/text analysis when
Claude can inspect the inputs. No separate provider key is needed in this mode.
Respect workspace, installation and data-transfer permissions. Never claim to
have inspected a modality unavailable to your host.
