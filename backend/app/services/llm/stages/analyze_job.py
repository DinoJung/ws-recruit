import json

from pydantic import ValidationError

from app.services.llm.base import BasePipelineStage, PipelineError
from app.services.llm.client import get_openai_client
from app.services.llm.schemas import AnalyzeJobOutput, PipelineContext


class AnalyzeJobStage(BasePipelineStage[PipelineContext, AnalyzeJobOutput]):
    def __init__(self) -> None:
        super().__init__("analyze_job")

    async def _run(self, input_data: PipelineContext) -> AnalyzeJobOutput:
        system_prompt = (
            "당신은 한국어 자기소개서 작성을 돕는 분석 어시스턴트입니다. "
            "3C4P 방법론 중 3C의 Company 관점에 집중해 채용공고를 구조화하세요. "
            "회사 가치/문화(Company), 핵심 역량, 주요 책임, 우대 요건, 직무 레벨, "
            "도메인 키워드를 정확히 추출하고 반드시 JSON 객체로만 응답하세요."
        )
        user_prompt = (
            "아래 채용공고 원문에서 요구사항을 추출해 주세요.\n"
            "출력 키는 다음만 사용하세요: "
            "company_values, required_skills, preferred_qualifications, "
            "key_responsibilities, position_level, domain_keywords\n\n"
            f"[채용공고]\n{input_data.job_posting_raw_text}"
        )

        try:
            client = get_openai_client()
            response = await client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                response_format={"type": "json_object"},
            )
            content = response.choices[0].message.content
            if not content:
                raise ValueError("OpenAI response content is empty")
            parsed_json = json.loads(content)
            return AnalyzeJobOutput.model_validate(parsed_json)
        except PipelineError:
            raise
        except (
            json.JSONDecodeError,
            ValidationError,
            IndexError,
            AttributeError,
            TypeError,
            ValueError,
        ) as error:
            raise PipelineError(
                stage=self.stage_name,
                message=f"Failed to parse analyze_job output: {error}",
                cause=error,
            ) from error
        except Exception as error:
            raise PipelineError(
                stage=self.stage_name,
                message="OpenAI analyze_job call failed",
                cause=error,
            ) from error
