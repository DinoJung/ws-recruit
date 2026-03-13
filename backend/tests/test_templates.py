import pytest

from app.services.template_loader import (
    get_templates_by_type,
    load_all_templates,
    load_template,
)


def test_load_all_templates() -> None:
    templates = load_all_templates()
    assert len(templates) == 6


def test_template_ids_are_unique() -> None:
    templates = load_all_templates()
    ids = [t.id for t in templates]
    assert len(ids) == len(set(ids))


def test_all_templates_have_forbidden_phrases() -> None:
    templates = load_all_templates()
    for t in templates:
        assert len(t.forbidden_phrases) >= 7, f"Template {t.id} has < 7 forbidden phrases"


def test_load_template_by_id() -> None:
    template = load_template("motivation_problem_awareness")
    assert template.question_type == "지원동기"
    assert template.variant == "문제인식형"


def test_load_template_not_found() -> None:
    with pytest.raises(ValueError, match="not found"):
        load_template("nonexistent_template")


def test_get_templates_by_type() -> None:
    motivation_templates = get_templates_by_type("지원동기")
    assert len(motivation_templates) == 2

    competency_templates = get_templates_by_type("직무역량")
    assert len(competency_templates) == 2

    teamwork_templates = get_templates_by_type("팀워크")
    assert len(teamwork_templates) == 2


def test_template_char_limits() -> None:
    templates = load_all_templates()
    for t in templates:
        assert t.char_limits == [500, 800, 1000, 1500]


def test_template_structure_has_sections() -> None:
    templates = load_all_templates()
    for t in templates:
        assert len(t.structure) >= 3


def test_prompt_template_has_placeholders() -> None:
    templates = load_all_templates()
    required_placeholders = [
        "{char_limit}",
        "{company_name}",
        "{position_title}",
        "{job_requirements}",
        "{experience_summary}",
    ]
    for t in templates:
        for placeholder in required_placeholders:
            assert placeholder in t.prompt_template, (
                f"Template {t.id} missing placeholder {placeholder}"
            )
