from tests.integration.conftest import (
    create_experiences,
    create_job_posting,
    register_and_login,
    trigger_generation,
)


async def test_user_cannot_access_others_experience(integration_client) -> None:
    user_a = await register_and_login(integration_client)
    user_b = await register_and_login(integration_client)
    experience = (
        await create_experiences(integration_client, user_a["access_token"], count=1)
    )[0]

    response = await integration_client.get(
        f"/api/v1/experiences/{experience['id']}",
        headers={"Authorization": f"Bearer {user_b['access_token']}"},
    )

    assert response.status_code in (403, 404)


async def test_user_cannot_generate_with_others_job_posting(integration_client) -> None:
    user_a = await register_and_login(integration_client)
    user_b = await register_and_login(integration_client)
    await create_experiences(integration_client, user_b["access_token"], count=3)
    job_posting = await create_job_posting(integration_client, user_a["access_token"])

    response = await integration_client.post(
        "/api/v1/generate/",
        headers={"Authorization": f"Bearer {user_b['access_token']}"},
        json={
            "job_posting_id": job_posting["id"],
            "question_type": "지원동기",
            "char_limit": 800,
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Job posting not found"


async def test_user_cannot_view_others_generation(integration_client) -> None:
    user_a = await register_and_login(integration_client)
    user_b = await register_and_login(integration_client)
    experiences = await create_experiences(integration_client, user_a["access_token"], count=3)
    job_posting = await create_job_posting(integration_client, user_a["access_token"])

    generation = await trigger_generation(
        integration_client,
        user_a["access_token"],
        job_posting["id"],
        question_type="지원동기",
        experience_ids=[experience["id"] for experience in experiences],
    )

    response = await integration_client.get(
        f"/api/v1/generate/{generation['id']}",
        headers={"Authorization": f"Bearer {user_b['access_token']}"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Generation not found"


async def test_user_cannot_delete_others_generation(integration_client) -> None:
    user_a = await register_and_login(integration_client)
    user_b = await register_and_login(integration_client)
    experiences = await create_experiences(integration_client, user_a["access_token"], count=3)
    job_posting = await create_job_posting(integration_client, user_a["access_token"])

    generation = await trigger_generation(
        integration_client,
        user_a["access_token"],
        job_posting["id"],
        question_type="지원동기",
        experience_ids=[experience["id"] for experience in experiences],
    )

    response = await integration_client.delete(
        f"/api/v1/generate/{generation['id']}",
        headers={"Authorization": f"Bearer {user_b['access_token']}"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Generation not found"
