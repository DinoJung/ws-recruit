from __future__ import annotations

from datetime import UTC, datetime
from time import perf_counter
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.experience import Experience
from app.models.generation import Generation, GenerationStatus
from app.models.job_posting import JobPosting
from app.services.llm.base import PipelineError
from app.services.llm.schemas import PipelineContext, PolishInput
from app.services.llm.stages.analyze_job import AnalyzeJobStage
from app.services.llm.stages.generate_draft import GenerateDraftStage
from app.services.llm.stages.match_experience import MatchExperienceStage
from app.services.llm.stages.polish import PolishStage


class CoverLetterPipeline:
    async def run(self, generation_id: str, db: AsyncSession) -> None:
        stage_name = "load_generation"
        total_started = perf_counter()

        generation = await db.get(Generation, generation_id)
        if generation is None:
            raise ValueError(f"Generation not found: {generation_id}")

        try:
            stage_name = "load_job_posting"
            job_posting = await db.get(JobPosting, generation.job_posting_id)
            if job_posting is None:
                raise ValueError(f"Job posting not found: {generation.job_posting_id}")

            stage_name = "load_experiences"
            experiences_result = await db.execute(
                select(Experience).where(
                    Experience.user_id == generation.user_id,
                    Experience.deleted_at.is_(None),
                )
            )
            all_experiences = list(experiences_result.scalars().all())

            selected_ids = {
                str(experience_id) for experience_id in generation.selected_experience_ids or []
            }
            selected_experiences = [
                experience
                for experience in all_experiences
                if str(experience.id) in selected_ids
            ]

            generation.status = GenerationStatus.PROCESSING
            await db.commit()

            context = PipelineContext(
                generation_id=str(generation.id),
                user_id=str(generation.user_id),
                job_posting_id=str(generation.job_posting_id),
                question_type=generation.question_type,
                template_id=generation.template_variant,
                char_limit=generation.char_limit or 800,
                tone=generation.tone or "balanced",
                company_name=job_posting.company_name,
                position_title=job_posting.position_title,
                job_posting_raw_text=job_posting.raw_text,
                experiences=[self._experience_to_dict(item) for item in all_experiences],
                selected_experiences=[
                    self._experience_to_dict(item) for item in selected_experiences
                ],
                analyzed_requirements=None,
            )

            stage_timings: dict[str, int] = {}

            analyze_stage = AnalyzeJobStage()
            match_stage = MatchExperienceStage()
            draft_stage = GenerateDraftStage()
            polish_stage = PolishStage()

            stage_name = "analyze_job"
            started = perf_counter()
            analyze_output = await self._execute_stage(analyze_stage, context)
            stage_timings[stage_name] = int((perf_counter() - started) * 1000)

            context.analyzed_requirements = analyze_output

            stage_name = "match_experience"
            started = perf_counter()
            await self._execute_stage(match_stage, context)
            stage_timings[stage_name] = int((perf_counter() - started) * 1000)

            stage_name = "generate_draft"
            started = perf_counter()
            draft_output = await self._execute_stage(draft_stage, context)
            stage_timings[stage_name] = int((perf_counter() - started) * 1000)

            stage_name = "polish"
            started = perf_counter()
            polish_input = PolishInput(context=context, draft=draft_output)
            polish_output = await self._execute_stage(polish_stage, polish_input)
            stage_timings[stage_name] = int((perf_counter() - started) * 1000)

            generation.status = GenerationStatus.COMPLETED
            generation.result_text = polish_output.polished_text
            generation.pipeline_metadata = {
                "stages": {
                    "analyze_job": {
                        "model": "gpt-4o-mini",
                        "timing_ms": stage_timings.get("analyze_job", 0),
                    },
                    "match_experience": {
                        "model": "gpt-4o-mini",
                        "timing_ms": stage_timings.get("match_experience", 0),
                    },
                    "generate_draft": {
                        "model": "gpt-4o",
                        "timing_ms": stage_timings.get("generate_draft", 0),
                    },
                    "polish": {
                        "model": "gpt-4o",
                        "timing_ms": stage_timings.get("polish", 0),
                    },
                },
                "total_timing_ms": int((perf_counter() - total_started) * 1000),
                "experiences_used": [str(item.id) for item in selected_experiences],
                "template_id": context.template_id,
            }
            generation.completed_at = datetime.now(UTC)
            await db.commit()
        except Exception as error:
            failed_stage = error.stage if isinstance(error, PipelineError) else stage_name
            generation.status = GenerationStatus.FAILED
            generation.pipeline_metadata = {
                "error": str(error),
                "stage": failed_stage,
            }
            generation.completed_at = None
            await db.commit()
            raise

    @staticmethod
    def _experience_to_dict(experience: Experience) -> dict[str, Any]:
        return {
            "id": str(experience.id),
            "title": experience.title,
            "description": experience.description,
            "three_c": experience.three_c,
            "four_p": experience.four_p,
            "tags": experience.tags,
        }

    async def _execute_stage(self, stage: Any, input_data: Any) -> Any:
        runner = getattr(stage, "run", None)
        if runner is not None:
            return await runner(input_data)
        return await stage.execute(input_data)
