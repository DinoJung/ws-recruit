import json

from app.services.llm.base import BasePipelineStage, PipelineError
from app.services.llm.client import get_openai_client
from app.services.llm.schemas import MatchResult, PipelineContext


class MatchExperienceStage(BasePipelineStage[PipelineContext, list[MatchResult]]):
    def __init__(self) -> None:
        super().__init__("match_experience")
        self.client = get_openai_client()
        self.model = "gpt-4o-mini"

    async def _run(self, input_data: PipelineContext) -> list[MatchResult]:
        if not input_data.experiences:
            return []

        if input_data.analyzed_requirements is None:
            return []

        system_prompt = (
            "당신은 한국어 커리어 컨설턴트입니다. 채용 요구사항과 지원자 경험을 비교하여 "
            "각 경험의 적합도를 0.0~1.0으로 평가하세요.\n"
            "반드시 한국어로 간결하게 설명하고, JSON만 반환하세요."
        )

        user_payload = {
            "analyzed_requirements": input_data.analyzed_requirements.model_dump(),
            "experiences": input_data.experiences,
            "output_schema": {
                "matches": [
                    {
                        "experience_id": "string",
                        "score": "float(0.0~1.0)",
                        "matching_keywords": ["string"],
                        "reasoning": "한국어 설명",
                    }
                ]
            },
        }

        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": system_prompt},
                    {
                        "role": "user",
                        "content": json.dumps(user_payload, ensure_ascii=False),
                    },
                ],
            )
        except Exception as error:
            raise PipelineError(
                stage=self.stage_name,
                message=f"OpenAI request failed: {error}",
                cause=error,
            ) from error

        try:
            content = response.choices[0].message.content
            parsed = json.loads(content or "{}")
            raw_matches = parsed.get("matches", [])
            results = [MatchResult.model_validate(match) for match in raw_matches]
        except Exception as error:
            raise PipelineError(
                stage=self.stage_name,
                message=f"Failed to parse match_experience response: {error}",
                cause=error,
            ) from error

        return sorted(results, key=lambda result: result.score, reverse=True)
