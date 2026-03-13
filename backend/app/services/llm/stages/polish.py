import json

from pydantic import ValidationError

from app.services.llm import client as llm_client
from app.services.llm.base import BasePipelineStage, PipelineError
from app.services.llm.schemas import PolishInput, PolishOutput

FORBIDDEN_PHRASES = [
    "저는 ~한 사람입니다",
    "이러한 경험을 통해",
    "~에 이바지하겠습니다",
    "패러다임",
    "시너지",
    "혁신적인 변화",
    "글로벌 리더",
    "도전정신",
    "열정을 가지고",
    "~의 핵심 역량을 보유",
    "저는 열정적인",
    "뛰어난 커뮤니케이션 능력",
    "다양한 경험을 바탕으로",
]


def get_openai_client():
    return llm_client.get_openai_client()


class PolishStage(BasePipelineStage[PolishInput, PolishOutput]):
    def __init__(self) -> None:
        super().__init__("polish")
        self.client = get_openai_client()
        self.model = "gpt-4o"

    async def _run(self, input_data: PolishInput) -> PolishOutput:
        char_limit = input_data.context.char_limit
        max_allowed = int(char_limit * 1.1)
        forbidden_lines = "\n".join(f"- {phrase}" for phrase in FORBIDDEN_PHRASES)

        system_prompt = (
            "당신은 한국어 비즈니스 라이팅 전문 에디터입니다. "
            "초안을 사람이 직접 쓴 글처럼 자연스럽고 설득력 있게 다듬으세요. "
            "추상적 표현과 AI 특유의 상투어를 제거하고 구체성과 진정성을 높이세요. "
            "응답은 반드시 JSON 객체만 반환하세요."
        )
        user_prompt = (
            "다음 자기소개서 초안을 정제해 주세요.\n"
            "요구사항:\n"
            f"1) 금지 표현을 삭제하거나 자연스럽게 대체하세요.\n{forbidden_lines}\n"
            f"2) 글자 수는 {char_limit}자를 목표로 하고 최대 {max_allowed}자를 넘기지 마세요.\n"
            f"3) 어조 가이드는 '{input_data.context.tone}' 입니다.\n"
            "4) 반환 JSON 키는 polished_text, forbidden_phrases_removed, "
            "tone_adjustments, quality_score만 사용하세요.\n\n"
            f"[초안]\n{input_data.draft.draft_text}"
        )

        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                response_format={"type": "json_object"},
            )
        except Exception as error:
            raise PipelineError(
                stage=self.stage_name,
                message="OpenAI polish call failed",
                cause=error,
            ) from error

        try:
            content = response.choices[0].message.content
            if not content:
                raise ValueError("OpenAI response content is empty")

            parsed_json = json.loads(content)
            polished_text = parsed_json.get("polished_text")
            if not isinstance(polished_text, str):
                raise ValueError("polished_text is missing or invalid")

            output_payload = {
                "polished_text": polished_text,
                "char_count": len(polished_text),
                "forbidden_phrases_removed": parsed_json.get("forbidden_phrases_removed", []),
                "tone_adjustments": parsed_json.get("tone_adjustments", []),
                "quality_score": parsed_json["quality_score"],
            }
            return PolishOutput.model_validate(output_payload)
        except (
            json.JSONDecodeError,
            ValidationError,
            KeyError,
            IndexError,
            AttributeError,
            TypeError,
            ValueError,
        ) as error:
            raise PipelineError(
                stage=self.stage_name,
                message=f"Failed to parse polish output: {error}",
                cause=error,
            ) from error
