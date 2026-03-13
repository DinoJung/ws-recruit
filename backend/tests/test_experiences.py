from uuid import uuid4

from httpx import AsyncClient


async def register_user(
    auth_client: AsyncClient,
    *,
    email: str | None = None,
) -> dict[str, str]:
    response = await auth_client.post(
        "/api/v1/auth/register",
        json={
            "email": email or f"{uuid4()}@example.com",
            "password": "super-secret",
            "name": "Test User",
        },
    )

    assert response.status_code == 201
    body = response.json()
    return {
        "access_token": body["access_token"],
        "authorization": f"Bearer {body['access_token']}",
    }


async def create_experience(
    auth_client: AsyncClient,
    auth_headers: dict[str, str],
    *,
    title: str = "신규 서비스 런칭 프로젝트",
) -> dict:
    response = await auth_client.post(
        "/api/v1/experiences/",
        headers=auth_headers,
        json={
            "title": title,
            "description": "사용자 전환율을 개선한 경험",
            "three_c": {
                "customer": "이탈률이 높은 고객군 분석",
                "company": "매출 증대가 필요한 상황",
                "competitor": "경쟁사 대비 느린 전환 흐름",
            },
            "four_p": {
                "product": "신규 온보딩 플로우",
                "price": "개발 리소스 2주 투입",
                "place": "웹 서비스 메인 퍼널",
                "promotion": "사내 공유 및 A/B 테스트",
            },
            "tags": ["성과", "협업"],
        },
    )

    assert response.status_code == 201
    return response.json()


async def test_list_experiences_returns_empty_list_initially(
    auth_client: AsyncClient,
    auth_headers: dict[str, str],
) -> None:
    response = await auth_client.get("/api/v1/experiences/", headers=auth_headers)

    assert response.status_code == 200
    assert response.json() == []


async def test_create_experience_returns_created_experience(
    auth_client: AsyncClient,
    auth_headers: dict[str, str],
) -> None:
    response = await auth_client.post(
        "/api/v1/experiences/",
        headers=auth_headers,
        json={
            "title": "마케팅 자동화 구축",
            "description": "CRM 세그먼트를 재구성한 경험",
            "three_c": {
                "customer": "잠재 고객 응답률 저조",
                "company": "영업 생산성 개선 필요",
                "competitor": "경쟁사는 자동화 메시지 운영",
            },
            "four_p": {
                "product": "자동화 캠페인",
                "price": "예산 재배분",
                "place": "CRM 워크플로우",
                "promotion": "성과 리포트 배포",
            },
            "tags": ["CRM", "자동화"],
        },
    )

    body = response.json()
    assert response.status_code == 201
    assert body["id"]
    assert body["user_id"]
    assert body["title"] == "마케팅 자동화 구축"
    assert body["description"] == "CRM 세그먼트를 재구성한 경험"
    assert body["three_c"]["customer"] == "잠재 고객 응답률 저조"
    assert body["four_p"]["product"] == "자동화 캠페인"
    assert body["tags"] == ["CRM", "자동화"]
    assert body["created_at"]
    assert body["updated_at"]


async def test_create_experience_applies_optional_defaults(
    auth_client: AsyncClient,
    auth_headers: dict[str, str],
) -> None:
    response = await auth_client.post(
        "/api/v1/experiences/",
        headers=auth_headers,
        json={"title": "기본값 확인"},
    )

    body = response.json()
    assert response.status_code == 201
    assert body["description"] == ""
    assert body["three_c"] is None
    assert body["four_p"] is None
    assert body["tags"] == []


async def test_get_experience_returns_single_experience(
    auth_client: AsyncClient,
    auth_headers: dict[str, str],
) -> None:
    experience = await create_experience(auth_client, auth_headers)

    response = await auth_client.get(
        f"/api/v1/experiences/{experience['id']}",
        headers=auth_headers,
    )

    body = response.json()
    assert response.status_code == 200
    assert body["id"] == experience["id"]
    assert body["title"] == experience["title"]
    assert body["tags"] == ["성과", "협업"]


async def test_get_other_users_experience_returns_forbidden(auth_client: AsyncClient) -> None:
    first_user = await register_user(auth_client)
    second_user = await register_user(auth_client)
    experience_response = await auth_client.post(
        "/api/v1/experiences/",
        headers={"Authorization": first_user["authorization"]},
        json={"title": "다른 사용자의 경험"},
    )
    experience_id = experience_response.json()["id"]

    response = await auth_client.get(
        f"/api/v1/experiences/{experience_id}",
        headers={"Authorization": second_user["authorization"]},
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Forbidden"


async def test_get_nonexistent_experience_returns_not_found(
    auth_client: AsyncClient,
    auth_headers: dict[str, str],
) -> None:
    response = await auth_client.get(
        f"/api/v1/experiences/{uuid4()}",
        headers=auth_headers,
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Experience not found"


async def test_update_experience_partially_updates_only_provided_fields(
    auth_client: AsyncClient,
    auth_headers: dict[str, str],
) -> None:
    experience = await create_experience(auth_client, auth_headers)

    response = await auth_client.put(
        f"/api/v1/experiences/{experience['id']}",
        headers=auth_headers,
        json={
            "title": "업데이트된 경험 제목",
            "tags": ["리더십"],
        },
    )

    body = response.json()
    assert response.status_code == 200
    assert body["title"] == "업데이트된 경험 제목"
    assert body["tags"] == ["리더십"]
    assert body["description"] == "사용자 전환율을 개선한 경험"
    assert body["three_c"]["customer"] == "이탈률이 높은 고객군 분석"
    assert body["four_p"]["product"] == "신규 온보딩 플로우"


async def test_delete_experience_soft_deletes_and_get_returns_not_found(
    auth_client: AsyncClient,
    auth_headers: dict[str, str],
) -> None:
    experience = await create_experience(auth_client, auth_headers)

    delete_response = await auth_client.delete(
        f"/api/v1/experiences/{experience['id']}",
        headers=auth_headers,
    )
    get_response = await auth_client.get(
        f"/api/v1/experiences/{experience['id']}",
        headers=auth_headers,
    )

    assert delete_response.status_code == 204
    assert delete_response.text == ""
    assert get_response.status_code == 404
    assert get_response.json()["detail"] == "Experience not found"


async def test_list_experiences_excludes_deleted_experience(
    auth_client: AsyncClient,
    auth_headers: dict[str, str],
) -> None:
    kept_experience = await create_experience(
        auth_client,
        auth_headers,
        title="남아있는 경험",
    )
    deleted_experience = await create_experience(
        auth_client,
        auth_headers,
        title="삭제될 경험",
    )

    delete_response = await auth_client.delete(
        f"/api/v1/experiences/{deleted_experience['id']}",
        headers=auth_headers,
    )
    list_response = await auth_client.get("/api/v1/experiences/", headers=auth_headers)

    body = list_response.json()
    assert delete_response.status_code == 204
    assert list_response.status_code == 200
    assert len(body) == 1
    assert body[0]["id"] == kept_experience["id"]


async def test_list_experiences_returns_only_current_users_records(
    auth_client: AsyncClient,
    auth_headers: dict[str, str],
) -> None:
    other_user = await register_user(auth_client)
    await create_experience(auth_client, auth_headers, title="내 경험")
    other_create_response = await auth_client.post(
        "/api/v1/experiences/",
        headers={"Authorization": other_user["authorization"]},
        json={"title": "다른 사람 경험"},
    )

    response = await auth_client.get("/api/v1/experiences/", headers=auth_headers)

    body = response.json()
    assert other_create_response.status_code == 201
    assert response.status_code == 200
    assert len(body) == 1
    assert body[0]["title"] == "내 경험"


async def test_unauthenticated_requests_return_unauthorized(
    auth_client: AsyncClient,
    auth_headers: dict[str, str],
) -> None:
    experience = await create_experience(auth_client, auth_headers)

    responses = [
        await auth_client.get("/api/v1/experiences/"),
        await auth_client.post("/api/v1/experiences/", json={"title": "미인증"}),
        await auth_client.get(f"/api/v1/experiences/{experience['id']}"),
        await auth_client.put(
            f"/api/v1/experiences/{experience['id']}",
            json={"title": "미인증 수정"},
        ),
        await auth_client.delete(f"/api/v1/experiences/{experience['id']}"),
    ]

    for response in responses:
        assert response.status_code == 401
        assert response.json()["detail"] == "Not authenticated"
