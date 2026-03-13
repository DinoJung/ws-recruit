from unittest.mock import AsyncMock, patch

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.generation import Generation, GenerationStatus
from app.services.llm.base import PipelineError
from app.services.llm.schemas import AnalyzeJobOutput, DraftOutput, MatchResult, PolishOutput
from app.services.pipeline import CoverLetterPipeline
from tests.factories import ExperienceFactory, GenerationFactory, JobPostingFactory, UserFactory


def _analyze_output() -> AnalyzeJobOutput:
    return AnalyzeJobOutput(
        company_values=["고객 중심"],
        required_skills=["Python"],
        preferred_qualifications=["AWS"],
        key_responsibilities=["백엔드 API 개발"],
        position_level="경력",
        domain_keywords=["SaaS"],
    )


def _draft_output() -> DraftOutput:
    return DraftOutput(
        draft_text="두괄식 초안입니다.",
        char_count=10,
        structure_used=["hook", "company_connection"],
        three_c_elements={"customer": "c", "company": "c", "competitor": "c"},
        four_p_elements={"product": "p", "price": "p", "place": "p", "promotion": "p"},
    )


def _polish_output() -> PolishOutput:
    return PolishOutput(
        polished_text="최종 정제 문장입니다.",
        char_count=12,
        forbidden_phrases_removed=[],
        tone_adjustments=["어조 정제"],
        quality_score=0.92,
    )


async def _seed_generation(
    db_session: AsyncSession,
    *,
    selected_experience_ids: list[str] | None = None,
) -> tuple[Generation, list[str]]:
    user = UserFactory.build()
    job_posting = JobPostingFactory.build(user_id=user.id)

    exp_a = ExperienceFactory.build(user_id=user.id, title="경험 A")
    exp_b = ExperienceFactory.build(user_id=user.id, title="경험 B")
    other_user = UserFactory.build()
    foreign_exp = ExperienceFactory.build(user_id=other_user.id, title="다른 사용자 경험")

    generation = GenerationFactory.build(
        user_id=user.id,
        job_posting_id=job_posting.id,
        selected_experience_ids=selected_experience_ids or [str(exp_a.id)],
        status=GenerationStatus.PENDING,
    )

    db_session.add_all([user, other_user, job_posting, exp_a, exp_b, foreign_exp, generation])
    await db_session.commit()

    return generation, [str(exp_a.id), str(exp_b.id)]


async def test_pipeline_happy_path_completes_generation(db_session: AsyncSession) -> None:
    generation, _ = await _seed_generation(db_session)
    pipeline = CoverLetterPipeline()

    with (
        patch(
            "app.services.pipeline.AnalyzeJobStage.run",
            new_callable=AsyncMock,
            create=True,
        ) as mock_analyze,
        patch(
            "app.services.pipeline.MatchExperienceStage.run",
            new_callable=AsyncMock,
            create=True,
        ) as mock_match,
        patch(
            "app.services.pipeline.GenerateDraftStage.run",
            new_callable=AsyncMock,
            create=True,
        ) as mock_draft,
        patch(
            "app.services.pipeline.PolishStage.run",
            new_callable=AsyncMock,
            create=True,
        ) as mock_polish,
    ):
        mock_analyze.return_value = _analyze_output()
        mock_match.return_value = [
            MatchResult(
                experience_id="exp-1",
                score=0.8,
                matching_keywords=["Python"],
                reasoning="요건 부합",
            )
        ]
        mock_draft.return_value = _draft_output()
        mock_polish.return_value = _polish_output()

        await pipeline.run(generation.id, db_session)

    await db_session.refresh(generation)
    assert generation.status == GenerationStatus.COMPLETED
    assert generation.result_text == "최종 정제 문장입니다."
    assert generation.pipeline_metadata is not None
    assert generation.pipeline_metadata["stages"]["analyze_job"]["model"] == "gpt-4o-mini"
    assert generation.pipeline_metadata["stages"]["polish"]["model"] == "gpt-4o"
    assert generation.completed_at is not None


async def test_pipeline_marks_failed_when_analyze_job_errors(db_session: AsyncSession) -> None:
    generation, _ = await _seed_generation(db_session)
    pipeline = CoverLetterPipeline()

    with patch(
        "app.services.pipeline.AnalyzeJobStage.run",
        new_callable=AsyncMock,
        side_effect=PipelineError(stage="analyze_job", message="failed to analyze"),
        create=True,
    ):
        with pytest.raises(PipelineError):
            await pipeline.run(generation.id, db_session)

    await db_session.refresh(generation)
    assert generation.status == GenerationStatus.FAILED
    assert generation.pipeline_metadata is not None
    assert "error" in generation.pipeline_metadata
    assert generation.pipeline_metadata["stage"] == "analyze_job"


async def test_pipeline_marks_failed_when_match_experience_errors(
    db_session: AsyncSession,
) -> None:
    generation, _ = await _seed_generation(db_session)
    pipeline = CoverLetterPipeline()

    with (
        patch(
            "app.services.pipeline.AnalyzeJobStage.run",
            new_callable=AsyncMock,
            create=True,
        ) as mock_analyze,
        patch(
            "app.services.pipeline.MatchExperienceStage.run",
            new_callable=AsyncMock,
            side_effect=RuntimeError("match failed"),
            create=True,
        ),
    ):
        mock_analyze.return_value = _analyze_output()

        with pytest.raises(RuntimeError):
            await pipeline.run(generation.id, db_session)

    await db_session.refresh(generation)
    assert generation.status == GenerationStatus.FAILED
    assert generation.pipeline_metadata is not None
    assert "error" in generation.pipeline_metadata
    assert generation.pipeline_metadata["stage"] == "match_experience"


async def test_pipeline_executes_stages_in_order(db_session: AsyncSession) -> None:
    generation, _ = await _seed_generation(db_session)
    pipeline = CoverLetterPipeline()
    call_order: list[str] = []

    async def analyze_side_effect(*args, **kwargs):
        call_order.append("analyze_job")
        return _analyze_output()

    async def match_side_effect(*args, **kwargs):
        call_order.append("match_experience")
        return []

    async def draft_side_effect(*args, **kwargs):
        call_order.append("generate_draft")
        return _draft_output()

    async def polish_side_effect(*args, **kwargs):
        call_order.append("polish")
        return _polish_output()

    with (
        patch(
            "app.services.pipeline.AnalyzeJobStage.run",
            new_callable=AsyncMock,
            side_effect=analyze_side_effect,
            create=True,
        ),
        patch(
            "app.services.pipeline.MatchExperienceStage.run",
            new_callable=AsyncMock,
            side_effect=match_side_effect,
            create=True,
        ),
        patch(
            "app.services.pipeline.GenerateDraftStage.run",
            new_callable=AsyncMock,
            side_effect=draft_side_effect,
            create=True,
        ),
        patch(
            "app.services.pipeline.PolishStage.run",
            new_callable=AsyncMock,
            side_effect=polish_side_effect,
            create=True,
        ),
    ):
        await pipeline.run(generation.id, db_session)

    assert call_order == ["analyze_job", "match_experience", "generate_draft", "polish"]


async def test_pipeline_filters_selected_experiences_for_context(
    db_session: AsyncSession,
) -> None:
    generation, experience_ids = await _seed_generation(db_session, selected_experience_ids=[])
    selected_id = experience_ids[1]
    generation.selected_experience_ids = [selected_id]
    await db_session.commit()

    pipeline = CoverLetterPipeline()

    with (
        patch(
            "app.services.pipeline.AnalyzeJobStage.run",
            new_callable=AsyncMock,
            create=True,
        ) as mock_analyze,
        patch(
            "app.services.pipeline.MatchExperienceStage.run",
            new_callable=AsyncMock,
            create=True,
        ) as mock_match,
        patch(
            "app.services.pipeline.GenerateDraftStage.run",
            new_callable=AsyncMock,
            create=True,
        ) as mock_draft,
        patch(
            "app.services.pipeline.PolishStage.run",
            new_callable=AsyncMock,
            create=True,
        ) as mock_polish,
    ):
        mock_analyze.return_value = _analyze_output()
        mock_match.return_value = []
        mock_draft.return_value = _draft_output()
        mock_polish.return_value = _polish_output()

        await pipeline.run(generation.id, db_session)

    assert mock_analyze.await_args is not None
    analyze_context = mock_analyze.await_args.args[0]
    assert len(analyze_context.experiences) == 2
    assert [item["id"] for item in analyze_context.selected_experiences] == [selected_id]
