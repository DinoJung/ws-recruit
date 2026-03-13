from unittest.mock import AsyncMock, patch

import pytest
from pydantic import BaseModel

from app.services.llm.base import BasePipelineStage, PipelineError
from app.services.llm.schemas import (
    AnalyzeJobOutput,
    DraftOutput,
    MatchResult,
    PipelineContext,
    PolishOutput,
)


class SimpleInput(BaseModel):
    text: str


class SimpleOutput(BaseModel):
    result: str


class MockStage(BasePipelineStage[SimpleInput, SimpleOutput]):
    def __init__(self, should_fail: bool = False) -> None:
        super().__init__("mock_stage")
        self.should_fail = should_fail

    async def _run(self, input_data: SimpleInput) -> SimpleOutput:
        if self.should_fail:
            raise ValueError("Mock failure")
        return SimpleOutput(result=f"processed: {input_data.text}")


async def test_stage_execute_success() -> None:
    stage = MockStage()
    result = await stage.execute(SimpleInput(text="hello"))
    assert result.result == "processed: hello"


async def test_stage_execute_calls_run_with_mock() -> None:
    stage = MockStage()
    mocked_result = SimpleOutput(result="mocked")

    with patch.object(stage, "_run", new=AsyncMock(return_value=mocked_result)) as mock_run:
        result = await stage.execute(SimpleInput(text="hello"))

    assert result == mocked_result
    mock_run.assert_awaited_once()


async def test_stage_execute_wraps_error() -> None:
    stage = MockStage(should_fail=True)

    with pytest.raises(PipelineError) as exc_info:
        await stage.execute(SimpleInput(text="hello"))

    assert exc_info.value.stage == "mock_stage"
    assert isinstance(exc_info.value.cause, ValueError)


async def test_stage_execute_passthrough_pipeline_error() -> None:
    stage = MockStage()
    pipeline_error = PipelineError(stage="mock_stage", message="already wrapped")

    with patch.object(stage, "_run", new=AsyncMock(side_effect=pipeline_error)):
        with pytest.raises(PipelineError) as exc_info:
            await stage.execute(SimpleInput(text="hello"))

    assert exc_info.value is pipeline_error


def test_build_system_prompt_with_phrases() -> None:
    stage = MockStage()
    result = stage._build_system_prompt("Base prompt.", ["금지표현1", "금지표현2"])
    assert "금지표현1" in result
    assert "금지표현2" in result
    assert "Base prompt." in result


def test_build_system_prompt_without_phrases() -> None:
    stage = MockStage()
    result = stage._build_system_prompt("Base prompt.", [])
    assert result == "Base prompt."


def test_analyze_job_output_schema() -> None:
    output = AnalyzeJobOutput(
        company_values=["혁신", "고객중심"],
        required_skills=["Python", "FastAPI"],
        preferred_qualifications=["AWS"],
        key_responsibilities=["백엔드 API 개발"],
        position_level="경력",
        domain_keywords=["SaaS", "B2B"],
    )

    assert output.position_level == "경력"


def test_match_result_score_bounds() -> None:
    result = MatchResult(
        experience_id="exp-001",
        score=0.85,
        matching_keywords=["Python"],
        reasoning="요건과 직접 연결됩니다.",
    )

    assert 0.0 <= result.score <= 1.0


def test_pipeline_context_schema() -> None:
    ctx = PipelineContext(
        generation_id="gen-001",
        user_id="user-001",
        job_posting_id="job-001",
        question_type="지원동기",
        template_id="motivation_problem_awareness",
        char_limit=800,
        tone="balanced",
        company_name="테스트 기업",
        position_title="백엔드 개발자",
        job_posting_raw_text="채용공고 내용",
        selected_experiences=[],
    )

    assert ctx.char_limit == 800


def test_draft_and_polish_output_schemas() -> None:
    draft = DraftOutput(
        draft_text="초안",
        char_count=2,
        structure_used=["intro", "body"],
        three_c_elements={"customer": "강조"},
        four_p_elements={"product": "설명"},
    )
    polished = PolishOutput(
        polished_text="정제본",
        char_count=3,
        quality_score=0.95,
    )

    assert draft.char_count == 2
    assert polished.quality_score == 0.95
