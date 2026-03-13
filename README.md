# AI 자소서 작성 에이전트

면접왕 이형의 3C4P 방법론 기반 경험 관리 + 합격 자소서 패턴 기반 맞춤형 자소서 자동 생성 MVP

## 기술 스택
- **Backend**: FastAPI + SQLAlchemy 2.0 async + Alembic + PostgreSQL 16
- **Frontend**: Next.js 15 (App Router) + Tailwind CSS
- **AI**: OpenAI GPT-4o / GPT-4o-mini (structured outputs)

## 시작하기

### 필수 요구사항
- Docker & Docker Compose
- Python 3.12+ (uv 패키지 매니저)
- Node.js 20+

### 설치
```bash
cp .env.example .env
# .env 파일에서 OPENAI_API_KEY와 JWT_SECRET을 실제 값으로 변경
make up        # PostgreSQL 시작
make migrate   # DB 마이그레이션 실행
cd backend && uv run uvicorn app.main:app --reload
cd frontend && npm run dev
```

## 테스트
```bash
make test-backend   # pytest
make test-frontend  # Vitest
```
