"""The venue study's arms (arms/venues/arms.yaml): what each adds to base prompt v2 and the
workspace."""

import hashlib
import shutil
from dataclasses import dataclass
from pathlib import Path

import yaml

from harness import REPO
from harness.arms import FRONTMATTER

ARMS = REPO / "arms/venues"
SKILLS = ARMS / "skills"

# Harness text (reviewed by Rich before it's frozen). The injected skill's wrapper is the first
# study's (harness/arms.py).
_LOADED = (
    "\nSkills are folders of instructions for particular tasks, in `skills/` in the working "
    "directory. When a request matches a skill's description, read its SKILL.md through Console "
    "before you start, and then any of its files it points you to.\n"
)
_INJECTED = (
    "\nThe following skill is available. Its files, including any references/, "
    "are in `skill/` in the working directory.\n"
)


def frontmatter(skill_md: Path) -> dict:
    m = FRONTMATTER.match(skill_md.read_text())
    if not m:
        raise SystemExit(f"{skill_md.relative_to(REPO)} has no frontmatter")
    return yaml.safe_load(m.group(0).strip("-\n"))


@dataclass(frozen=True)
class Arm:
    name: str
    description: str
    system_prompt: str
    # Where each skill goes in the workspace: {"skills/great-tables": <frozen dir>, ...}
    files: dict[str, Path]
    # The skills offered by name (skills_loaded), for the record of which were opened
    offered: tuple[str, ...] = ()

    @property
    def hash(self) -> str:
        """Hash of everything the arm gives the model: the system prompt, plus each skill's
        workspace path and its tree."""
        h = hashlib.sha256(self.system_prompt.encode())
        for dest, src in sorted(self.files.items()):
            for path in sorted(p for p in src.rglob("*") if p.is_file()):
                h.update(f"{dest}/{path.relative_to(src).as_posix()}".encode())
                h.update(path.read_bytes())
        return h.hexdigest()

    def populate(self, workspace: Path) -> None:
        for dest, src in self.files.items():
            shutil.copytree(src, workspace / dest)


def _skill(name: str, arm: str) -> Path:
    path = SKILLS / name
    if not (path / "SKILL.md").is_file():
        raise SystemExit(
            f"arm {arm!r}: skill {name!r} isn't frozen into {SKILLS.relative_to(REPO)} "
            "(run harness/freeze_skill.py --venues)"
        )
    return path


def load(name: str) -> Arm:
    arms = yaml.safe_load((ARMS / "arms.yaml").read_text())
    if name not in arms:
        raise SystemExit(f"unknown arm {name!r}; arms/venues/arms.yaml defines {', '.join(arms)}")
    spec = arms[name] or {}
    system_prompt = (ARMS / "base_prompt.md").read_text()
    files: dict[str, Path] = {}
    offered: tuple[str, ...] = ()

    if "skills" in spec:
        offered = tuple(spec["skills"])
        entries = []
        for skill in offered:
            src = _skill(skill, name)
            meta = frontmatter(src / "SKILL.md")
            if meta.get("name") != skill:
                raise SystemExit(f"skills/{skill}/SKILL.md names itself {meta.get('name')!r}")
            entries.append(
                f"<skill>\n<name>{skill}</name>\n"
                f"<description>{' '.join(str(meta['description']).split())}</description>\n"
                f"<location>skills/{skill}/SKILL.md</location>\n</skill>"
            )
            files[f"skills/{skill}"] = src
        system_prompt += _LOADED + "<available_skills>\n" + "\n".join(entries)
        system_prompt += "\n</available_skills>\n"
    if "inject" in spec:
        src = _skill(spec["inject"], name)
        body = FRONTMATTER.sub("", (src / "SKILL.md").read_text())
        system_prompt += _INJECTED + f'<skill name="{spec["inject"]}">\n{body.strip()}\n</skill>\n'
        files["skill"] = src
    return Arm(name, spec.get("description", ""), system_prompt, files, offered)
