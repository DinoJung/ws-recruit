import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from app.services.llm.base import PipelineError
from app.services.llm.schemas import AnalyzeJobOutput, PipelineContext
from app.services.llm.stages.analyze_job import AnalyzeJobStage


def _build_context(job_text: str = "백엔드 개발자 채용공고") -> PipelineContext:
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
        job_posting_raw_text=job_text,
        selected_experiences=[],
    )


def _mock_openai_response(payload: str) -> SimpleNamespace:
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=payload))],
    )


async def test_analyze_job_parses_well_formed_json() -> None:
    stage = AnalyzeJobStage()
    data = {
        "company_values": ["고객 중심", "협업"],
        "required_skills": ["Python", "FastAPI"],
        "preferred_qualifications": ["AWS"],
        "key_responsibilities": ["API 설계 및 개발"],
        "position_level": "경력",
        "domain_keywords": ["SaaS", "B2B"],
    }

    with patch("app.services.llm.stages.analyze_job.get_openai_client") as mock_get_client:
        mock_get_client.return_value.chat.completions.create = AsyncMock(
            return_value=_mock_openai_response(json.dumps(data, ensure_ascii=False)),
        )

        result = await stage.execute(_build_context())

    assert result == AnalyzeJobOutput.model_validate(data)


async def test_analyze_job_handles_empty_required_skills() -> None:
    stage = AnalyzeJobStage()
    data = {
        "company_values": ["문제 해결"],
        "required_skills": [],
        "preferred_qualifications": ["Docker"],
        "key_responsibilities": ["서비스 운영"],
        "position_level": "무관",
        "domain_keywords": ["플랫폼"],
    }

    with patch("app.services.llm.stages.analyze_job.get_openai_client") as mock_get_client:
        mock_get_client.return_value.chat.completions.create = AsyncMock(
            return_value=_mock_openai_response(json.dumps(data, ensure_ascii=False)),
        )

        result = await stage.execute(_build_context())

    assert result.required_skills == []


async def test_analyze_job_raises_pipeline_error_for_malformed_json() -> None:
    stage = AnalyzeJobStage()

    with patch("app.services.llm.stages.analyze_job.get_openai_client") as mock_get_client:
        mock_get_client.return_value.chat.completions.create = AsyncMock(
            return_value=_mock_openai_response("{invalid-json"),
        )

        with pytest.raises(PipelineError) as exc_info:
            await stage.execute(_build_context())

    assert exc_info.value.stage == "analyze_job"


async def test_analyze_job_raises_pipeline_error_for_openai_error() -> None:
    stage = AnalyzeJobStage()

    with patch("app.services.llm.stages.analyze_job.get_openai_client") as mock_get_client:
        mock_get_client.return_value.chat.completions.create = AsyncMock(
            side_effect=RuntimeError("OpenAI unavailable"),
        )

        with pytest.raises(PipelineError) as exc_info:
            await stage.execute(_build_context())

    assert exc_info.value.stage == "analyze_job"
    assert isinstance(exc_info.value.cause, RuntimeError)


async def test_analyze_job_uses_gpt_4o_mini_model() -> None:
    stage = AnalyzeJobStage()
    data = {
        "company_values": [],
        "required_skills": [],
        "preferred_qualifications": [],
        "key_responsibilities": [],
        "position_level": "신입",
        "domain_keywords": [],
    }

    with patch("app.services.llm.stages.analyze_job.get_openai_client") as mock_get_client:
        mock_create = AsyncMock(return_value=_mock_openai_response(json.dumps(data)))
        mock_get_client.return_value.chat.completions.create = mock_create

        await stage.execute(_build_context())

    await_args = mock_create.await_args
    assert await_args is not None
    assert await_args.kwargs["model"] == "gpt-4o-mini"


async def test_analyze_job_prompt_includes_job_posting_text() -> None:
    stage = AnalyzeJobStage()
    job_text = "우리 회사는 FastAPI 기반 백엔드 엔지니어를 찾습니다."
    data = {
        "company_values": [],
        "required_skills": [],
        "preferred_qualifications": [],
        "key_responsibilities": [],
        "position_level": "무관",
        "domain_keywords": [],
    }

    with patch("app.services.llm.stages.analyze_job.get_openai_client") as mock_get_client:
        mock_create = AsyncMock(
            return_value=_mock_openai_response(json.dumps(data, ensure_ascii=False)),
        )
        mock_get_client.return_value.chat.completions.create = mock_create

        await stage.execute(_build_context(job_text=job_text))

    await_args = mock_create.await_args
    assert await_args is not None
    messages = await_args.kwargs["messages"]
    assert any(job_text in message["content"] for message in messages)


async def test_analyze_job_uses_json_object_response_format() -> None:
    stage = AnalyzeJobStage()
    data = {
        "company_values": [],
        "required_skills": [],
        "preferred_qualifications": [],
        "key_responsibilities": [],
        "position_level": "무관",
        "domain_keywords": [],
    }

    with patch("app.services.llm.stages.analyze_job.get_openai_client") as mock_get_client:
        mock_create = AsyncMock(return_value=_mock_openai_response(json.dumps(data)))
        mock_get_client.return_value.chat.completions.create = mock_create

        await stage.execute(_build_context())

    await_args = mock_create.await_args
    assert await_args is not None
    assert await_args.kwargs["response_format"] == {"type": "json_object"}


async def test_analyze_job_output_list_fields_are_strings() -> None:
    stage = AnalyzeJobStage()
    data = {
        "company_values": ["협업"],
        "required_skills": ["Python", "FastAPI"],
        "preferred_qualifications": ["Kubernetes"],
        "key_responsibilities": ["API 개발", "성능 최적화"],
        "position_level": "경력",
        "domain_keywords": ["AI", "MLOps"],
    }

    with patch("app.services.llm.stages.analyze_job.get_openai_client") as mock_get_client:
        mock_get_client.return_value.chat.completions.create = AsyncMock(
            return_value=_mock_openai_response(json.dumps(data, ensure_ascii=False)),
        )

        result = await stage.execute(_build_context())

    for field in [
        result.company_values,
        result.required_skills,
        result.preferred_qualifications,
        result.key_responsibilities,
        result.domain_keywords,
    ]:
        assert all(isinstance(item, str) for item in field)
