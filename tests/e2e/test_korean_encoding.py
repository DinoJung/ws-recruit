from __future__ import annotations


async def test_korean_text_round_trip(
    e2e_client,
    register_and_login,
    create_experience,
    create_job_posting,
    trigger_generation,
) -> None:
    tokens = await register_and_login(e2e_client)
    access_token = tokens["access_token"]

    expected_experience_title = "한글 인코딩 검증 ★ 경험 ※"
    expected_experience_description = "특수문자 검증: ★ ※ ㄱ ㅎ 가 힣"
    created_experience = await create_experience(
        e2e_client,
        access_token,
        {
            "title": expected_experience_title,
            "description": expected_experience_description,
            "three_c": {
                "customer": "고객 요구사항 정리",
                "company": "조직 목표 정렬",
                "competitor": "경쟁 환경 분석",
            },
            "four_p": {
                "product": "실행안 도출",
                "price": "비용 대비 효과 확보",
                "place": "적용 채널 선정",
                "promotion": "커뮤니케이션 계획",
            },
            "tags": ["한글", "인코딩"],
        },
    )

    experience_get_response = await e2e_client.get(
        f"/api/v1/experiences/{created_experience['id']}",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert experience_get_response.status_code == 200
    fetched_experience = experience_get_response.json()
    assert fetched_experience["title"] == expected_experience_title
    assert fetched_experience["description"] == expected_experience_description

    expected_job_raw_text = "삼성전자 마케팅 공고 원문 테스트: 고객 중심 실행, 데이터 기반 개선, 협업 중심 운영"
    created_job = await create_job_posting(
        e2e_client,
        access_token,
        {
            "company_name": "삼성전자",
            "position_title": "마케팅 전략",
            "raw_text": expected_job_raw_text,
        },
    )

    job_get_response = await e2e_client.get(
        f"/api/v1/jobs/{created_job['id']}",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert job_get_response.status_code == 200
    fetched_job = job_get_response.json()
    assert fetched_job["raw_text"] == expected_job_raw_text

    expected_generation_text = (
        "한글 결과 검증 문장입니다. ★, ※, ㄱ, ㅎ, 가, 힣 문자를 포함해도 저장과 조회가 정확히 유지됩니다."
    )
    created_generation = await trigger_generation(
        e2e_client,
        access_token,
        created_job["id"],
        question_type="지원동기",
        char_limit=800,
        result_text_override=expected_generation_text,
    )

    generation_get_response = await e2e_client.get(
        f"/api/v1/generate/{created_generation['id']}",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert generation_get_response.status_code == 200
    fetched_generation = generation_get_response.json()
    assert fetched_generation["result_text"] == expected_generation_text
