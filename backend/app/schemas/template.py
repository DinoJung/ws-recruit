from pydantic import BaseModel


class TemplateSection(BaseModel):
    section: str
    description: str
    max_sentences: int
    required_elements: list[str]


class Template(BaseModel):
    id: str
    question_type: str
    variant: str
    name_ko: str
    description: str
    tone_default: str
    char_limits: list[int]
    structure: list[TemplateSection]
    prompt_template: str
    forbidden_phrases: list[str]
