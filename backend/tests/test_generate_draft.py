import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from app.schemas.template import Template, TemplateSection
from app.services.llm.base import PipelineError
from app.services.llm.schemas import (
    AnalyzeJobOutput,
    DraftOutput,
    PipelineContext,
)
from app.services.llm.stages.generate_draft import GenerateDraftStage

STAGE_MODULE = "app.services.llm.stages.generate_draft"


def _patch_template():
    return patch(f"{STAGE_MODULE}.load_template", return_value=_build_template())


def _patch_client():
    return patch(f"{STAGE_MODULE}.get_openai_client")


def _build_context(
    experiences: list[dict] | None = None,
    selected_experiences: list[dict] | None = None,
    analyzed_requirements: AnalyzeJobOutput | None = None,
) -> PipelineContext:
    return PipelineContext(
        generation_id="gen-001",
        user_id="user-001",
        job_posting_id="job-001",
        question_type="지원동기",
        template_id="motivation_problem_awareness",
        char_limit=800,
        tone="balanced",
        company_name="테스트 기업",
        position_title="백엔드 개발자",
        job_posting_raw_text="FastAPI 기반 서버 개발 및 운영",
        experiences=experiences or [],
        selected_experiences=selected_experiences or [],
        analyzed_requirements=analyzed_requirements
        or AnalyzeJobOutput(
            company_values=["고객 중심", "실행력"],
            required_skills=["Python", "FastAPI"],
            preferred_qualifications=["AWS"],
            key_responsibilities=["API 설계 및 개발"],
            position_level="경력",
            domain_keywords=["SaaS"],
        ),
    )


def _build_template() -> Template:
    return Template(
        id="motivation_problem_awareness",
        question_type="지원동기",
        variant="문제인식형",
        name_ko="지원동기 - 문제인식형",
        description="문제 인식 기반 템플릿",
        tone_default="balanced",
        char_limits=[500, 800, 1000],
        structure=[
            TemplateSection(
                section="hook",
                description="두괄식 도입",
                max_sentences=2,
                required_elements=["수치", "문제 인식 계기"],
            ),
            TemplateSection(
                section="company_connection",
                description="기업 연결",
                max_sentences=3,
                required_elements=["기업 역량", "직무 연결"],
            ),
        ],
        prompt_template="",
        forbidden_phrases=["이러한 경험을 통해"],
    )


def _mock_openai_response(payload: str) -> SimpleNamespace:
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=payload))],
    )


def _draft_payload(draft_text: str = "첫 문장 결론. 근거를 제시합니다.") -> dict:
    return {
        "draft_text": draft_text,
        "structure_used": ["hook", "company_connection", "commitment"],
        "three_c_elements": {
            "customer": "고객 문제를 정의함",
            "company": "회사 역량과 연결함",
            "competitor": "대안 대비 차별점을 제시함",
        },
        "four_p_elements": {
            "product": "성과를 제시함",
            "price": "가치/효율을 설명함",
            "place": "적용 맥락을 설명함",
            "promotion": "전달 방식과 확산을 설명함",
        },
    }


async def test_generate_draft_success_returns_draft_output() -> None:
    stage = GenerateDraftStage()
    payload = _draft_payload()

    with (
        _patch_template(),
        _patch_client() as mock_get_client,
    ):
        mock_get_client.return_value.chat.completions.create = AsyncMock(
            return_value=_mock_openai_response(json.dumps(payload, ensure_ascii=False)),
        )

        result = await stage.execute(_build_context())

    assert isinstance(result, DraftOutput)
    assert result.draft_text


async def test_generate_draft_computes_char_count_from_draft_text() -> None:
    stage = GenerateDraftStage()
    draft_text = "결론 먼저 제시합니다."
    payload = _draft_payload(draft_text=draft_text)

    with (
        _patch_template(),
        _patch_client() as mock_get_client,
    ):
        mock_get_client.return_value.chat.completions.create = AsyncMock(
            return_value=_mock_openai_response(json.dumps(payload, ensure_ascii=False)),
        )

        result = await stage.execute(_build_context())

    assert result.char_count == len(draft_text)


async def test_generate_draft_uses_gpt_4o_model() -> None:
    stage = GenerateDraftStage()
    payload = _draft_payload()

    with (
        _patch_template(),
        _patch_client() as mock_get_client,
    ):
        mock_create = AsyncMock(
            return_value=_mock_openai_response(json.dumps(payload, ensure_ascii=False)),
        )
        mock_get_client.return_value.chat.completions.create = mock_create

        await stage.execute(_build_context())

    await_args = mock_create.await_args
    assert await_args is not None
    assert await_args.kwargs["model"] == "gpt-4o"


async def test_generate_draft_uses_json_object_response_format() -> None:
    stage = GenerateDraftStage()
    payload = _draft_payload()

    with (
        _patch_template(),
        _patch_client() as mock_get_client,
    ):
        mock_create = AsyncMock(
            return_value=_mock_openai_response(json.dumps(payload, ensure_ascii=False)),
        )
        mock_get_client.return_value.chat.completions.create = mock_create

        await stage.execute(_build_context())

    await_args = mock_create.await_args
    assert await_args is not None
    assert await_args.kwargs["response_format"] == {"type": "json_object"}


async def test_generate_draft_prompt_includes_template_sections() -> None:
    stage = GenerateDraftStage()
    payload = _draft_payload()

    with (
        _patch_template(),
        _patch_client() as mock_get_client,
    ):
        mock_create = AsyncMock(
            return_value=_mock_openai_response(json.dumps(payload, ensure_ascii=False)),
        )
        mock_get_client.return_value.chat.completions.create = mock_create

        await stage.execute(_build_context())

    await_args = mock_create.await_args
    assert await_args is not None
    user_prompt = await_args.kwargs["messages"][1]["content"]
    assert "[템플릿 구조]" in user_prompt
    assert "섹션: hook" in user_prompt
    assert "섹션: company_connection" in user_prompt


async def test_generate_draft_prompt_includes_job_requirements() -> None:
    stage = GenerateDraftStage()
    payload = _draft_payload()
    context = _build_context(
        analyzed_requirements=AnalyzeJobOutput(
            company_values=["고객 집착"],
            required_skills=["Python", "비동기 처리"],
            preferred_qualifications=[],
            key_responsibilities=["백엔드 API 설계"],
            position_level="경력",
            domain_keywords=[],
        ),
    )

    with (
        _patch_template(),
        _patch_client() as mock_get_client,
    ):
        mock_create = AsyncMock(
            return_value=_mock_openai_response(json.dumps(payload, ensure_ascii=False)),
        )
        mock_get_client.return_value.chat.completions.create = mock_create

        await stage.execute(context)

    await_args = mock_create.await_args
    assert await_args is not None
    user_prompt = await_args.kwargs["messages"][1]["content"]
    assert "company_values" in user_prompt
    assert "required_skills" in user_prompt
    assert "key_responsibilities" in user_prompt
    assert "고객 집착" in user_prompt


async def test_generate_draft_prompt_prefers_selected_experiences_when_present() -> None:
    stage = GenerateDraftStage()
    payload = _draft_payload()
    context = _build_context(
        experiences=[{"id": "exp-fallback", "title": "fallback"}],
        selected_experiences=[{"id": "exp-selected", "title": "선택된 경험"}],
    )

    with (
        _patch_template(),
        _patch_client() as mock_get_client,
    ):
        mock_create = AsyncMock(
            return_value=_mock_openai_response(json.dumps(payload, ensure_ascii=False)),
        )
        mock_get_client.return_value.chat.completions.create = mock_create

        await stage.execute(context)

    await_args = mock_create.await_args
    assert await_args is not None
    user_prompt = await_args.kwargs["messages"][1]["content"]
    assert "exp-selected" in user_prompt
    assert "exp-fallback" not in user_prompt


async def test_generate_draft_raises_pipeline_error_for_malformed_json() -> None:
    stage = GenerateDraftStage()

    with (
        _patch_template(),
        _patch_client() as mock_get_client,
    ):
        mock_get_client.return_value.chat.completions.create = AsyncMock(
            return_value=_mock_openai_response("{not-json"),
        )

        with pytest.raises(PipelineError) as exc_info:
            await stage.execute(_build_context())

    assert exc_info.value.stage == "generate_draft"
