import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.services.llm.base import PipelineError
from app.services.llm.schemas import (
    DraftOutput,
    ForbiddenPhraseFound,
    PipelineContext,
    PolishInput,
    PolishOutput,
)
from app.services.llm.stages.polish import FORBIDDEN_PHRASES, PolishStage


def _build_context() -> PipelineContext:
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
        job_posting_raw_text="백엔드 개발자 채용공고",
        selected_experiences=[],
    )


def _build_draft(draft_text: str = "초안 본문입니다.") -> DraftOutput:
    return DraftOutput(
        draft_text=draft_text,
        char_count=len(draft_text),
        structure_used=["문제 인식", "행동", "성과"],
        three_c_elements={"customer": "고객", "company": "회사", "competitor": "경쟁사"},
        four_p_elements={"product": "제품", "price": "가격", "place": "채널", "promotion": "홍보"},
    )


def _build_input(draft_text: str = "초안 본문입니다.") -> PolishInput:
    return PolishInput(context=_build_context(), draft=_build_draft(draft_text=draft_text))


def _mock_openai_response(payload: str) -> SimpleNamespace:
    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=payload))])


def _make_stage_with_mocked_client(
    mock_response: object | Exception,
) -> tuple[PolishStage, MagicMock]:
    mock_client = MagicMock()
    if isinstance(mock_response, Exception):
        mock_client.chat.completions.create = AsyncMock(side_effect=mock_response)
    else:
        mock_client.chat.completions.create = AsyncMock(return_value=mock_response)

    with patch("app.services.llm.client.get_openai_client", return_value=mock_client):
        stage = PolishStage()

    return stage, mock_client


async def test_polish_success_returns_polish_output() -> None:
    payload = {
        "polished_text": "구체적인 수치와 맥락으로 다듬은 문장입니다.",
        "forbidden_phrases_removed": [],
        "tone_adjustments": ["추상 표현 축소"],
        "quality_score": 0.85,
    }
    stage, _ = _make_stage_with_mocked_client(
        _mock_openai_response(json.dumps(payload, ensure_ascii=False)),
    )

    result = await stage.execute(_build_input())

    assert isinstance(result, PolishOutput)
    assert result.polished_text == payload["polished_text"]
    assert result.quality_score == payload["quality_score"]


async def test_forbidden_phrases_removed_is_forbidden_phrase_found_list() -> None:
    payload = {
        "polished_text": "지원 직무 맥락에 맞게 수정한 문장입니다.",
        "forbidden_phrases_removed": [
            {
                "phrase": "시너지",
                "position": 12,
                "replacement_suggestion": "협업 효과",
            }
        ],
        "tone_adjustments": ["상투어 제거"],
        "quality_score": 0.77,
    }
    stage, _ = _make_stage_with_mocked_client(
        _mock_openai_response(json.dumps(payload, ensure_ascii=False)),
    )

    result = await stage.execute(_build_input())

    assert result.forbidden_phrases_removed
    assert all(
        isinstance(found, ForbiddenPhraseFound) for found in result.forbidden_phrases_removed
    )


async def test_quality_score_is_between_zero_and_one() -> None:
    payload = {
        "polished_text": "품질 점수 범위 테스트 문장",
        "forbidden_phrases_removed": [],
        "tone_adjustments": [],
        "quality_score": 1.0,
    }
    stage, _ = _make_stage_with_mocked_client(_mock_openai_response(json.dumps(payload)))

    result = await stage.execute(_build_input())

    assert 0.0 <= result.quality_score <= 1.0


async def test_char_count_is_computed_from_polished_text() -> None:
    polished_text = "최종 문장"
    payload = {
        "polished_text": polished_text,
        "forbidden_phrases_removed": [],
        "tone_adjustments": [],
        "quality_score": 0.65,
    }
    stage, _ = _make_stage_with_mocked_client(_mock_openai_response(json.dumps(payload)))

    result = await stage.execute(_build_input())

    assert result.char_count == len(polished_text)


async def test_polish_uses_gpt_4o_model() -> None:
    payload = {
        "polished_text": "모델 확인",
        "forbidden_phrases_removed": [],
        "tone_adjustments": [],
        "quality_score": 0.7,
    }
    stage, mock_client = _make_stage_with_mocked_client(_mock_openai_response(json.dumps(payload)))

    await stage.execute(_build_input())

    assert mock_client.chat.completions.create.await_args.kwargs["model"] == "gpt-4o"


async def test_prompt_includes_forbidden_phrases_list() -> None:
    payload = {
        "polished_text": "프롬프트 검증",
        "forbidden_phrases_removed": [],
        "tone_adjustments": [],
        "quality_score": 0.72,
    }
    stage, mock_client = _make_stage_with_mocked_client(_mock_openai_response(json.dumps(payload)))

    await stage.execute(_build_input())

    messages = mock_client.chat.completions.create.await_args.kwargs["messages"]
    user_prompt = messages[1]["content"]
    assert all(phrase in user_prompt for phrase in FORBIDDEN_PHRASES)


async def test_prompt_includes_draft_text() -> None:
    draft_text = "저는 열정적인 지원자입니다. 이러한 경험을 통해 성장했습니다."
    payload = {
        "polished_text": "지원 직무에 맞춰 구체적으로 정리한 문장입니다.",
        "forbidden_phrases_removed": [],
        "tone_adjustments": ["표현 구체화"],
        "quality_score": 0.8,
    }
    stage, mock_client = _make_stage_with_mocked_client(
        _mock_openai_response(json.dumps(payload, ensure_ascii=False)),
    )

    await stage.execute(_build_input(draft_text=draft_text))

    messages = mock_client.chat.completions.create.await_args.kwargs["messages"]
    assert draft_text in messages[1]["content"]


async def test_malformed_json_raises_pipeline_error() -> None:
    stage, _ = _make_stage_with_mocked_client(_mock_openai_response("{bad-json"))

    with pytest.raises(PipelineError) as exc_info:
        await stage.execute(_build_input())

    assert exc_info.value.stage == "polish"


async def test_openai_error_raises_pipeline_error() -> None:
    stage, _ = _make_stage_with_mocked_client(RuntimeError("rate limit"))

    with pytest.raises(PipelineError) as exc_info:
        await stage.execute(_build_input())

    assert exc_info.value.stage == "polish"
