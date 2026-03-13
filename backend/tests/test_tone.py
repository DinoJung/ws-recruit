import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.llm.schemas import DraftOutput, PipelineContext, PolishInput
from app.services.llm.stages.polish import FORBIDDEN_PHRASES, PolishStage
from app.services.llm.tone_validator import validate_tone


def _build_context(char_limit: int = 800) -> PipelineContext:
    return PipelineContext(
        generation_id="gen-001",
        user_id="user-001",
        job_posting_id="job-001",
        question_type="지원동기",
        template_id="motivation_problem_awareness",
        char_limit=char_limit,
        tone="balanced",
        company_name="테스트 기업",
        position_title="백엔드 개발자",
        job_posting_raw_text="백엔드 개발자 채용공고",
        selected_experiences=[],
    )


def _build_draft(draft_text: str) -> DraftOutput:
    return DraftOutput(
        draft_text=draft_text,
        char_count=len(draft_text),
        structure_used=["문제 인식", "행동", "성과"],
        three_c_elements={
            "customer": "고객",
            "company": "회사",
            "competitor": "경쟁사",
        },
        four_p_elements={
            "product": "제품",
            "price": "가격",
            "place": "채널",
            "promotion": "홍보",
        },
    )


def _build_input(draft_text: str, char_limit: int = 800) -> PolishInput:
    return PolishInput(
        context=_build_context(char_limit=char_limit),
        draft=_build_draft(draft_text),
    )


def _mock_openai_response(payload: dict) -> SimpleNamespace:
    return SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(content=json.dumps(payload, ensure_ascii=False))
            )
        ]
    )


def _make_stage_with_mocked_client(payload: dict) -> tuple[PolishStage, MagicMock]:
    mock_client = MagicMock()
    mock_client.chat.completions.create = AsyncMock(return_value=_mock_openai_response(payload))

    with patch("app.services.llm.stages.polish.get_openai_client", return_value=mock_client):
        stage = PolishStage()

    return stage, mock_client


async def test_polish_stage_removes_forbidden_phrases() -> None:
    raw_text = "저는 열정적인 지원자이며 이러한 경험을 통해 팀에 시너지를 만들겠습니다."
    payload = {
        "polished_text": (
            "고객 문의 흐름을 다시 설계해 처리 시간을 줄인 경험을 "
            "직무에 맞게 정리했습니다."
        ),
        "forbidden_phrases_removed": [],
        "tone_adjustments": ["상투어 제거"],
        "quality_score": 0.86,
    }
    stage, _ = _make_stage_with_mocked_client(payload)

    result = await stage.execute(_build_input(raw_text))

    assert validate_tone(result.polished_text).has_forbidden is False


async def test_polish_output_passes_tone_validator() -> None:
    payload = {
        "polished_text": (
            "반복되던 장애 대응 절차를 문서화하고 담당자 간 확인 순서를 조정해 "
            "평균 복구 시간을 낮췄습니다."
        ),
        "forbidden_phrases_removed": [],
        "tone_adjustments": ["구체성 강화"],
        "quality_score": 0.91,
    }
    stage, _ = _make_stage_with_mocked_client(payload)

    result = await stage.execute(_build_input("초안입니다."))
    report = validate_tone(result.polished_text)

    assert report.has_forbidden is False
    assert report.char_count == result.char_count


async def test_tone_report_on_raw_vs_polished() -> None:
    raw_text = "저는 성실한 사람입니다. 이러한 경험을 통해 회사에 이바지하겠습니다."
    payload = {
        "polished_text": (
            "문제 원인을 먼저 정리하고 우선순위를 재조정해 운영 공백을 줄인 경험을 "
            "직무 맥락에 맞게 풀었습니다."
        ),
        "forbidden_phrases_removed": [],
        "tone_adjustments": ["금지 표현 삭제"],
        "quality_score": 0.88,
    }
    stage, _ = _make_stage_with_mocked_client(payload)

    result = await stage.execute(_build_input(raw_text))
    raw_report = validate_tone(raw_text)
    polished_report = validate_tone(result.polished_text)

    assert raw_report.has_forbidden is True
    assert polished_report.has_forbidden is False


async def test_char_limit_800_compliance() -> None:
    polished_text = "가" * 799
    payload = {
        "polished_text": polished_text,
        "forbidden_phrases_removed": [],
        "tone_adjustments": [],
        "quality_score": 0.79,
    }
    stage, _ = _make_stage_with_mocked_client(payload)

    result = await stage.execute(_build_input("초안입니다.", char_limit=800))

    assert result.char_count == 799
    assert result.char_count <= 880


async def test_char_limit_500_compliance() -> None:
    polished_text = "나" * 498
    payload = {
        "polished_text": polished_text,
        "forbidden_phrases_removed": [],
        "tone_adjustments": [],
        "quality_score": 0.81,
    }
    stage, _ = _make_stage_with_mocked_client(payload)

    result = await stage.execute(_build_input("초안입니다.", char_limit=500))

    assert result.char_count == 498
    assert result.char_count <= 550


async def test_all_forbidden_phrases_in_prompt() -> None:
    payload = {
        "polished_text": "문장을 다듬었습니다.",
        "forbidden_phrases_removed": [],
        "tone_adjustments": [],
        "quality_score": 0.8,
    }
    stage, mock_client = _make_stage_with_mocked_client(payload)

    await stage.execute(_build_input("초안입니다."))

    messages = mock_client.chat.completions.create.await_args.kwargs["messages"]
    system_prompt = messages[0]["content"]
    user_prompt = messages[1]["content"]

    assert "한국어 비즈니스 라이팅 전문 에디터" in system_prompt
    assert all(phrase in user_prompt for phrase in FORBIDDEN_PHRASES)
