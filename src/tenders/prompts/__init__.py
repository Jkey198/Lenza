"""Versioned prompt files. Version = file stem, it is part of the LLM cache key."""

from dataclasses import dataclass
from pathlib import Path
from string import Template

PROMPTS_DIR = Path(__file__).parent


@dataclass(frozen=True)
class Prompt:
    version: str
    system: str
    user: Template

    def render(self, **values: object) -> tuple[str, str]:
        return self.system, self.user.safe_substitute({k: str(v) for k, v in values.items()})


def load_prompt(version: str) -> Prompt:
    text = (PROMPTS_DIR / f"{version}.md").read_text(encoding="utf-8")
    _, _, rest = text.partition("## system\n")
    system, _, user = rest.partition("## user\n")
    return Prompt(version=version, system=system.strip(), user=Template(user.strip()))
