import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.services.llm.base import PipelineError
from app.services.llm.schemas import AnalyzeJobOutput, MatchResult, PipelineContext
from app.services.llm.stages.match_experience import MatchExperienceStage


def make_context(experiences: list[dict] | None = None) -> PipelineContext:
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
        job_posting_raw_text="Python/FastAPI 기반 백엔드 개발",
        experiences=experiences or [],
        analyzed_requirements=AnalyzeJobOutput(
            company_values=["고객집착", "실행력"],
            required_skills=["Python", "FastAPI"],
            preferred_qualifications=["AWS"],
            key_responsibilities=["백엔드 API 개발"],
            position_level="경력",
            domain_keywords=["SaaS", "B2B"],
        ),
    )


def make_openai_response(payload: dict) -> MagicMock:
    return MagicMock(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(content=json.dumps(payload, ensure_ascii=False)),
            )
        ],
    )


def make_experience(exp_id: str, title: str, tags: list[str] | None = None) -> dict:
    return {
        "id": exp_id,
        "title": title,
        "description": "...",
        "three_c": {},
        "four_p": {},
        "tags": tags or [],
    }


def make_stage_with_mocked_client(
    mock_response: MagicMock | Exception,
) -> tuple[MatchExperienceStage, MagicMock]:
    mock_client = MagicMock()
    if isinstance(mock_response, Exception):
        mock_client.chat.completions.create = AsyncMock(side_effect=mock_response)
    else:
        mock_client.chat.completions.create = AsyncMock(return_value=mock_response)

    with patch(
        "app.services.llm.stages.match_experience.get_openai_client",
        return_value=mock_client,
    ):
        stage = MatchExperienceStage()

    return stage, mock_client


async def test_returns_sorted_match_results_descending() -> None:
    response = make_openai_response(
        {
            "matches": [
                {
                    "experience_id": "exp-2",
                    "score": 0.42,
                    "matching_keywords": ["FastAPI"],
                    "reasoning": "경험은 일부 요건과 일치합니다.",
                },
                {
                    "experience_id": "exp-1",
                    "score": 0.91,
                    "matching_keywords": ["Python", "API"],
                    "reasoning": "핵심 요건과 직접적으로 연결됩니다.",
                },
            ]
        },
    )
    stage, _ = make_stage_with_mocked_client(response)
    context = make_context(
        experiences=[
            make_experience("exp-1", "백엔드 개발", ["Python"]),
            make_experience("exp-2", "운영 자동화", ["FastAPI"]),
        ],
    )

    result = await stage.execute(context)

    assert [item.experience_id for item in result] == ["exp-1", "exp-2"]
    assert all(isinstance(item, MatchResult) for item in result)


async def test_handles_empty_experiences_without_openai_call() -> None:
    response = make_openai_response({"matches": []})
    stage, mock_client = make_stage_with_mocked_client(response)
    context = make_context(experiences=[])

    result = await stage.execute(context)

    assert result == []
    mock_client.chat.completions.create.assert_not_awaited()


async def test_validates_score_range() -> None:
    response = make_openai_response(
        {
            "matches": [
                {
                    "experience_id": "exp-1",
                    "score": 1.2,
                    "matching_keywords": ["Python"],
                    "reasoning": "점수가 잘못되었습니다.",
                }
            ]
        },
    )
    stage, _ = make_stage_with_mocked_client(response)
    context = make_context(experiences=[make_experience("exp-1", "백엔드")])

    with pytest.raises(PipelineError):
        await stage.execute(context)


async def test_uses_gpt_4o_mini_model() -> None:
    response = make_openai_response({"matches": []})
    stage, mock_client = make_stage_with_mocked_client(response)
    context = make_context(experiences=[make_experience("exp-1", "백엔드")])

    await stage.execute(context)

    assert mock_client.chat.completions.create.await_args.kwargs["model"] == "gpt-4o-mini"


async def test_prompt_includes_experience_and_job_requirements() -> None:
    response = make_openai_response({"matches": []})
    stage, mock_client = make_stage_with_mocked_client(response)
    context = make_context(
        experiences=[
            {
                "id": "exp-1",
                "title": "Python API 개발",
                "description": "FastAPI로 결제 API를 구축",
                "three_c": {"customer": "고객 문의 분석"},
                "four_p": {"product": "결제 안정화"},
                "tags": ["Python", "FastAPI"],
            }
        ],
    )

    await stage.execute(context)

    call_kwargs = mock_client.chat.completions.create.await_args.kwargs
    messages = call_kwargs["messages"]
    assert "한국어 커리어 컨설턴트" in messages[0]["content"]
    assert "Python API 개발" in messages[1]["content"]
    assert "FastAPI" in messages[1]["content"]
    assert "required_skills" in messages[1]["content"]


async def test_malformed_json_raises_pipeline_error() -> None:
    mock_response = MagicMock(
        choices=[SimpleNamespace(message=SimpleNamespace(content="{not-json"))],
    )
    stage, _ = make_stage_with_mocked_client(mock_response)
    context = make_context(experiences=[make_experience("exp-1", "백엔드")])

    with pytest.raises(PipelineError) as exc_info:
        await stage.execute(context)

    assert exc_info.value.stage == "match_experience"


async def test_openai_error_raises_pipeline_error() -> None:
    stage, _ = make_stage_with_mocked_client(RuntimeError("rate limit"))
    context = make_context(experiences=[make_experience("exp-1", "백엔드")])

    with pytest.raises(PipelineError) as exc_info:
        await stage.execute(context)

    assert exc_info.value.stage == "match_experience"


async def test_returns_empty_when_matches_are_empty() -> None:
    response = make_openai_response({"matches": []})
    stage, _ = make_stage_with_mocked_client(response)
    context = make_context(experiences=[make_experience("exp-1", "백엔드")])

    result = await stage.execute(context)

    assert result == []


async def test_output_scores_are_sorted_descending_even_if_response_is_unsorted() -> None:
    response = make_openai_response(
        {
            "matches": [
                {
                    "experience_id": "exp-1",
                    "score": 0.33,
                    "matching_keywords": ["Python"],
                    "reasoning": "보통 수준 적합도입니다.",
                },
                {
                    "experience_id": "exp-3",
                    "score": 0.88,
                    "matching_keywords": ["FastAPI", "SaaS"],
                    "reasoning": "요건과 높은 수준으로 일치합니다.",
                },
                {
                    "experience_id": "exp-2",
                    "score": 0.51,
                    "matching_keywords": ["API"],
                    "reasoning": "일부 핵심 키워드가 맞습니다.",
                },
            ]
        },
    )
    stage, _ = make_stage_with_mocked_client(response)
    context = make_context(
        experiences=[
            make_experience("exp-1", "경험1"),
            make_experience("exp-2", "경험2"),
            make_experience("exp-3", "경험3"),
        ],
    )

    result = await stage.execute(context)

    assert [item.score for item in result] == [0.88, 0.51, 0.33]
