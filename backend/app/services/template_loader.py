from pathlib import Path

import yaml

from app.schemas.template import Template

TEMPLATES_DIR = Path(__file__).parent.parent.parent.parent / "templates"


def load_template(template_id: str) -> Template:
    """Load a template by its ID."""
    for yaml_file in TEMPLATES_DIR.glob("*.yaml"):
        with open(yaml_file, encoding="utf-8") as f:
            data = yaml.safe_load(f)
        if data.get("id") == template_id:
            return Template(**data)
    raise ValueError(f"Template '{template_id}' not found")


def load_all_templates() -> list[Template]:
    """Load all available templates."""
    templates = []
    for yaml_file in sorted(TEMPLATES_DIR.glob("*.yaml")):
        with open(yaml_file, encoding="utf-8") as f:
            data = yaml.safe_load(f)
        templates.append(Template(**data))
    return templates


def get_templates_by_type(question_type: str) -> list[Template]:
    """Get all templates for a specific question type."""
    return [t for t in load_all_templates() if t.question_type == question_type]
