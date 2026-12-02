from pathlib import Path
from app.config import SKILLS_DIR


def _parse_skill_file(path: Path) -> tuple[dict[str, str], str]:
    """Split a skill markdown file into YAML frontmatter metadata and body instructions."""
    raw = path.read_text(encoding="utf-8").strip()
    if not raw.startswith("---"):
        return {"name": path.stem, "description": ""}, raw

    parts = raw.split("---", 2)
    if len(parts) < 3:
        return {"name": path.stem, "description": ""}, raw

    meta: dict[str, str] = {}
    for line in parts[1].strip().splitlines():
        if ":" in line:
            key, val = line.split(":", 1)
            meta[key.strip()] = val.strip()
    meta.setdefault("name", path.stem)
    meta.setdefault("description", "")
    return meta, parts[2].strip()


def _discover_skills() -> dict[str, tuple[dict[str, str], str]]:
    """Discover skill markdown files under `agents/skills/`."""
    skills: dict[str, tuple[dict[str, str], str]] = {}
    candidates = list(SKILLS_DIR.glob("*.md")) + list(SKILLS_DIR.glob("*/SKILL.md"))
    for path in sorted(candidates):
        meta, body = _parse_skill_file(path)
        skills[meta["name"]] = (meta, body)
    return skills


def get_skill_catalog() -> str:
    """Return only skill names and descriptions for initial agent skill selection."""
    skills = _discover_skills()
    return "\n".join(
        f"- `{name}`: {meta['description']}"
        for name, (meta, _) in skills.items()
    )


def read_skill_instructions(skill_name: str) -> str:
    """Load the full runbook body for a selected skill (progressive disclosure)."""
    skills = _discover_skills()
    if skill_name not in skills:
        return f"Skill '{skill_name}' not found. Available skills: {list(skills.keys())}"
    _, body = skills[skill_name]
    return body

