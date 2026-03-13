from __future__ import annotations

import re

from app.services.llm.tone_validator import FORBIDDEN_PHRASES


async def test_full_system_e2e_flow(
    e2e_client,
    register_and_login,
    create_experience,
    create_job_posting,
    trigger_generation,
) -> None:
    health_response = await e2e_client.get("/api/v1/health")
    assert health_response.status_code == 200

    tokens = await register_and_login(e2e_client)
    access_token = tokens["access_token"]

    exp1 = await create_experience(
        e2e_client,
        access_token,
        {
            "title": "마케팅 인턴 캠페인 최적화",
            "description": "퍼포먼스 광고 성과를 분석하고 개선했습니다.",
            "three_c": {
                "customer": "전환율이 낮은 신규 고객군",
                "company": "CAC 절감과 매출 개선 목표",
                "competitor": "경쟁사는 숏폼 기반 유입 확대",
            },
            "four_p": {
                "product": "랜딩 구조 개선과 메시지 재정렬",
                "price": "예산 재배분으로 비용 효율 강화",
                "place": "검색/디스플레이 채널 믹스 조정",
                "promotion": "A/B 테스트 기반 소재 운영",
            },
            "tags": ["marketing", "intern"],
        },
    )
    exp2 = await create_experience(
        e2e_client,
        access_token,
        {
            "title": "데이터 분석 프로젝트",
            "description": "대시보드 구축으로 지표 해석 속도를 높였습니다.",
            "three_c": {
                "customer": "현업 팀의 리포트 작성 부담 증가",
                "company": "의사결정 리드타임 단축 필요",
                "competitor": "유사 서비스는 자동 리포팅 제공",
            },
            "four_p": {
                "product": "KPI 대시보드 템플릿 개발",
                "price": "수작업 시간 40% 절감",
                "place": "주간 리뷰 프로세스에 적용",
                "promotion": "부서 교육으로 사용률 확산",
            },
            "tags": ["data", "project"],
        },
    )
    exp3 = await create_experience(
        e2e_client,
        access_token,
        {
            "title": "팀 리더십 경험",
            "description": "협업 체계를 개선해 일정 준수율을 높였습니다.",
            "three_c": {
                "customer": "내부 의뢰 부서의 긴급 요청 증가",
                "company": "분기 내 프로젝트 완수 필요",
                "competitor": "외부 대행사는 빠른 실행력을 보유",
            },
            "four_p": {
                "product": "우선순위 보드와 스프린트 운영",
                "price": "재작업률 감소로 리소스 절약",
                "place": "크로스펑셔널 협업 환경",
                "promotion": "데일리 싱크로 리스크 조기 공유",
            },
            "tags": ["team", "leadership"],
        },
    )

    assert exp1["id"] and exp2["id"] and exp3["id"]

    job = await create_job_posting(
        e2e_client,
        access_token,
        {
            "company_name": "삼성전자",
            "position_title": "마케팅 전략",
            "raw_text": (
                "삼성전자 마케팅 직무는 시장 데이터 기반 전략 수립, 캠페인 기획 및 성과 분석,"
                " 유관 부서와의 협업을 통한 실행력을 요구합니다."
                " 고객 인사이트 도출과 메시지 최적화 경험을 우대합니다."
            ),
        },
    )

    generation_support = await trigger_generation(
        e2e_client,
        access_token,
        job["id"],
        question_type="지원동기",
        char_limit=800,
    )
    result_text = generation_support["result_text"]
    assert generation_support["status"] == "completed"
    assert result_text
    assert re.search(r"[가-힣]", result_text)
    for phrase in FORBIDDEN_PHRASES:
        assert phrase.replace("~", "") not in result_text
    assert 720 <= len(result_text) <= 880

    generation_competency = await trigger_generation(
        e2e_client,
        access_token,
        job["id"],
        question_type="직무역량",
        char_limit=800,
    )
    assert generation_competency["status"] == "completed"
    assert len(generation_competency["result_text"]) >= 620

    generation_teamwork = await trigger_generation(
        e2e_client,
        access_token,
        job["id"],
        question_type="팀워크",
        char_limit=800,
    )
    assert generation_teamwork["status"] == "completed"
    assert len(generation_teamwork["result_text"]) >= 520

    list_response = await e2e_client.get(
        "/api/v1/generate/",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert list_response.status_code == 200
    body = list_response.json()
    assert body["total"] == 3
    assert len(body["items"]) == 3
