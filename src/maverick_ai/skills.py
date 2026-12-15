# SPDX-License-Identifier: MPL-2.0
"""Install the bundled skill into an explicitly selected workspace."""
from importlib.resources import files
from pathlib import Path

DESTINATIONS = {"codex": ".agents/skills", "claude-code": ".claude/skills",
                "gemini": ".gemini/skills"}


def install_skill(agent: str, workspace: Path) -> Path:
    workspace = workspace.resolve(strict=True)
    if not workspace.is_dir():
        raise ValueError("Workspace must be a directory")
    relative = Path(DESTINATIONS[agent]) / "maverick-ai"
    target = workspace / relative
    # Do not follow pre-existing symlinks or overwrite a skill.
    for path in [workspace.joinpath(*relative.parts[:i]) for i in range(1, len(relative.parts) + 1)]:
        if path.is_symlink():
            raise ValueError("Refusing symlink in skill destination")
    target.mkdir(parents=True, exist_ok=False)
    text = files("maverick_ai").joinpath("resources").joinpath("SKILL.md").read_text(encoding="utf-8")
    with (target / "SKILL.md").open("x", encoding="utf-8") as stream:
        stream.write(text)
    return target
