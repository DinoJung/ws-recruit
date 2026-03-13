import json

from app.services.llm.base import BasePipelineStage, PipelineError
from app.services.llm.client import get_openai_client
from app.services.llm.schemas import DraftOutput, PipelineContext
from app.services.template_loader import load_template


class GenerateDraftStage(BasePipelineStage[PipelineContext, DraftOutput]):
    def __init__(self) -> None:
        super().__init__("generate_draft")
        self.model = "gpt-4o"

    async def _run(self, input_data: PipelineContext) -> DraftOutput:
        template = load_template(input_data.template_id)
        experiences = (
            input_data.selected_experiences
            if input_data.selected_experiences
            else input_data.experiences[:3]
        )

        if input_data.analyzed_requirements:
            requirements = input_data.analyzed_requirements.model_dump()
        else:
            requirements = {
                "company_values": [],
                "required_skills": [],
                "key_responsibilities": [],
            }

        structure_lines = [
            (
                f"- 섹션: {section.section}\\n"
                f"  목적: {section.description}\\n"
                f"  최대 문장 수: {section.max_sentences}\\n"
                f"  필수 요소: {', '.join(section.required_elements)}"
            )
            for section in template.structure
        ]

        tone_guide = {
            "formal": "격식 있고 신뢰감 있는 비즈니스 문체",
            "balanced": "전문성과 가독성을 균형 있게 유지하는 비즈니스 문체",
            "semi_formal": "친근하지만 예의를 지키는 준격식 문체",
        }

        base_system_prompt = (
            "당신은 한국어 자기소개서 작성 전문가입니다. 반드시 한국어로 작성하세요. "
            "결과물은 두괄식으로 시작하고 K-STAR-K 구조(키워드→S→T→A→R→K)를 지켜야 합니다. "
            "경험은 3C(Customer/Company/Competitor)와 "
            "4P(Product/Price/Place/Promotion) 관점으로 연결하세요. "
            "모든 주장에는 가능한 한 수치 또는 구체 지표를 넣고, 기업/직무 맥락과 직접 연결하세요. "
            "응답은 반드시 JSON 객체만 반환하세요."
        )
        system_prompt = self._build_system_prompt(
            base_system_prompt,
            template.forbidden_phrases,
        )

        user_prompt = (
            "아래 정보를 바탕으로 자소서 초안을 작성하세요.\\n\\n"
            "[회사/직무 맥락]\\n"
            f"- 기업명: {input_data.company_name}\\n"
            f"- 직무명: {input_data.position_title}\\n"
            f"- 채용공고 원문: {input_data.job_posting_raw_text}\\n"
            f"- 글자 수 제한: {input_data.char_limit}자\\n"
            f"- 톤: {input_data.tone} "
            f"({tone_guide.get(input_data.tone, tone_guide['balanced'])})\\n\\n"
            "[템플릿 구조]\\n"
            f"- 템플릿 ID: {template.id}\\n"
            f"- 템플릿 이름: {template.name_ko}\\n"
            f"- 변형: {template.variant}\\n"
            f"{chr(10).join(structure_lines)}\\n\\n"
            "[직무 요구사항 분석 결과]\\n"
            f"- company_values: {requirements.get('company_values', [])}\\n"
            f"- required_skills: {requirements.get('required_skills', [])}\\n"
            f"- key_responsibilities: {requirements.get('key_responsibilities', [])}\\n\\n"
            "[활용 경험(우선순위 반영)]\\n"
            f"{json.dumps(experiences, ensure_ascii=False, indent=2)}\\n\\n"
            "[출력 스키마]\\n"
            "JSON 객체로만 응답하고 아래 키를 반드시 포함하세요.\\n"
            "{\\n"
            '  "draft_text": "string",\\n'
            '  "structure_used": ["string"],\\n'
            '  "three_c_elements": '
            '{"customer": "string", "company": "string", '
            '"competitor": "string"},\\n'
            '  "four_p_elements": '
            '{"product": "string", "price": "string", '
            '"place": "string", "promotion": "string"}\\n'
            "}"
        )

        try:
            client = get_openai_client()
            response = await client.chat.completions.create(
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
                message="OpenAI generate_draft call failed",
                cause=error,
            ) from error

        try:
            content = response.choices[0].message.content
            if not content:
                raise ValueError("OpenAI response content is empty")

            parsed = json.loads(content)
            draft_text = parsed["draft_text"]
            return DraftOutput(
                draft_text=draft_text,
                char_count=len(draft_text),
                structure_used=parsed["structure_used"],
                three_c_elements=parsed["three_c_elements"],
                four_p_elements=parsed["four_p_elements"],
            )
        except Exception as error:
            raise PipelineError(
                stage=self.stage_name,
                message=f"Failed to parse generate_draft output: {error}",
                cause=error,
            ) from error
