from pydantic import AliasChoices, BaseModel, Field


class AnalyzeJobOutput(BaseModel):
    company_values: list[str] = Field(
        default_factory=list,
        description="기업 핵심 가치/문화 키워드",
    )
    required_skills: list[str] = Field(
        default_factory=list,
        description="필수 기술/소프트 스킬",
    )
    preferred_qualifications: list[str] = Field(
        default_factory=list,
        description="우대 요건",
    )
    key_responsibilities: list[str] = Field(
        default_factory=list,
        description="핵심 담당 업무",
    )
    position_level: str = Field(description='포지션 경력 레벨: "신입" | "경력" | "무관"')
    domain_keywords: list[str] = Field(
        default_factory=list,
        description="산업/도메인 특화 키워드",
    )


class MatchResult(BaseModel):
    experience_id: str
    score: float = Field(
        ge=0.0,
        le=1.0,
        description="관련도 점수 0~1",
        validation_alias=AliasChoices("score", "relevance_score"),
    )
    matching_keywords: list[str] = Field(
        default_factory=list,
        description="매칭된 키워드",
        validation_alias=AliasChoices("matching_keywords", "matched_requirements"),
    )
    reasoning: str = Field(
        description="경험 적합도 설명",
        validation_alias=AliasChoices("reasoning", "three_c_alignment"),
    )
    four_p_strength: str | None = None
    recommendation: str | None = None

    @property
    def relevance_score(self) -> float:
        return self.score

    @property
    def matched_requirements(self) -> list[str]:
        return self.matching_keywords

    @property
    def three_c_alignment(self) -> str:
        return self.reasoning


class DraftOutput(BaseModel):
    draft_text: str = Field(description="생성된 자소서 초안")
    char_count: int = Field(description="글자 수")
    structure_used: list[str] = Field(description="사용된 구조 섹션 목록")
    three_c_elements: dict[str, str] = Field(description="3C 요소 활용 현황")
    four_p_elements: dict[str, str] = Field(description="4P 요소 활용 현황")


class PolishInput(BaseModel):
    context: "PipelineContext"
    draft: DraftOutput


class ForbiddenPhraseFound(BaseModel):
    phrase: str
    position: int
    replacement_suggestion: str


class PolishOutput(BaseModel):
    polished_text: str = Field(description="정제된 최종 자소서")
    char_count: int = Field(description="최종 글자 수")
    forbidden_phrases_removed: list[ForbiddenPhraseFound] = Field(
        default_factory=list,
        description="제거된 금지 표현 목록",
    )
    tone_adjustments: list[str] = Field(
        default_factory=list,
        description="어투 조정 내역",
    )
    quality_score: float = Field(
        ge=0.0,
        le=1.0,
        description="품질 점수 0~1",
    )


class PipelineContext(BaseModel):
    generation_id: str
    user_id: str
    job_posting_id: str
    question_type: str
    template_id: str
    char_limit: int
    tone: str
    company_name: str
    position_title: str
    job_posting_raw_text: str = Field(
        validation_alias=AliasChoices("job_posting_raw_text", "job_raw_text"),
    )
    selected_experiences: list[dict] = Field(default_factory=list)
    experiences: list[dict] = Field(default_factory=list)
    analyzed_requirements: AnalyzeJobOutput | None = None
