import uuid
from datetime import UTC, datetime

import factory

from app.models.experience import Experience
from app.models.generation import Generation, GenerationStatus, ToneType
from app.models.job_posting import JobPosting
from app.models.user import User


class UserFactory(factory.Factory):
    class Meta:
        model = User

    id = factory.LazyFunction(lambda: str(uuid.uuid4()))
    email = factory.Sequence(lambda n: f"user{n}@example.com")
    hashed_password = "$2b$12$fakehashfortest"
    name = factory.Faker("name")
    deleted_at = None


class ExperienceFactory(factory.Factory):
    class Meta:
        model = Experience

    id = factory.LazyFunction(lambda: str(uuid.uuid4()))
    user_id = factory.LazyFunction(lambda: str(uuid.uuid4()))
    title = factory.Faker("sentence", nb_words=4)
    description = factory.Faker("paragraph")
    three_c = factory.LazyFunction(
        lambda: {
            "customer": "고객 관점 설명",
            "company": "회사 관점 설명",
            "competitor": "경쟁사 관점 설명",
        }
    )
    four_p = factory.LazyFunction(
        lambda: {
            "product": "성과물 설명",
            "price": "투입 가치",
            "place": "맥락 설명",
            "promotion": "전달 방식",
        }
    )
    tags = factory.LazyFunction(lambda: ["개발", "협업"])
    deleted_at = None


class JobPostingFactory(factory.Factory):
    class Meta:
        model = JobPosting

    id = factory.LazyFunction(lambda: str(uuid.uuid4()))
    user_id = factory.LazyFunction(lambda: str(uuid.uuid4()))
    company_name = factory.Faker("company")
    position_title = factory.Sequence(lambda n: f"Backend Engineer {n}")
    raw_text = factory.Faker("paragraph", nb_sentences=10)
    analyzed_requirements = None
    source_url = None


class GenerationFactory(factory.Factory):
    class Meta:
        model = Generation

    id = factory.LazyFunction(lambda: str(uuid.uuid4()))
    user_id = factory.LazyFunction(lambda: str(uuid.uuid4()))
    job_posting_id = factory.LazyFunction(lambda: str(uuid.uuid4()))
    question_type = "지원동기"
    template_variant = "문제인식형"
    status = GenerationStatus.PENDING
    tone = ToneType.BALANCED
    char_limit = 800
    selected_experience_ids = factory.LazyFunction(lambda: [str(uuid.uuid4())])
    result_text = None
    pipeline_metadata = None
    created_at = factory.LazyFunction(lambda: datetime.now(UTC))
    completed_at = None
