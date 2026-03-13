from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.generation import Generation
from tests.integration.conftest import (
    create_experiences,
    create_job_posting,
    register_and_login,
    trigger_generation,
)


async def test_full_flow_support_motivation(integration_client) -> None:
    tokens = await register_and_login(integration_client)
    experiences = await create_experiences(integration_client, tokens["access_token"], count=3)
    job_posting = await create_job_posting(integration_client, tokens["access_token"])

    generation = await trigger_generation(
        integration_client,
        tokens["access_token"],
        job_posting["id"],
        question_type="지원동기",
        char_limit=800,
        experience_ids=[experience["id"] for experience in experiences],
    )

    assert generation["status"] == "completed"
    assert generation["question_type"] == "지원동기"
    assert generation["result_text"]


async def test_full_flow_job_competency(integration_client) -> None:
    tokens = await register_and_login(integration_client)
    experiences = await create_experiences(integration_client, tokens["access_token"], count=3)
    job_posting = await create_job_posting(integration_client, tokens["access_token"])

    generation = await trigger_generation(
        integration_client,
        tokens["access_token"],
        job_posting["id"],
        question_type="직무역량",
        char_limit=800,
        experience_ids=[experience["id"] for experience in experiences],
    )

    assert generation["status"] == "completed"
    assert generation["question_type"] == "직무역량"
    assert generation["result_text"]


async def test_full_flow_teamwork(integration_client) -> None:
    tokens = await register_and_login(integration_client)
    experiences = await create_experiences(integration_client, tokens["access_token"], count=3)
    job_posting = await create_job_posting(integration_client, tokens["access_token"])

    generation = await trigger_generation(
        integration_client,
        tokens["access_token"],
        job_posting["id"],
        question_type="팀워크",
        char_limit=800,
        experience_ids=[experience["id"] for experience in experiences],
    )

    assert generation["status"] == "completed"
    assert generation["question_type"] == "팀워크"
    assert generation["result_text"]


async def test_full_flow_char_limit_500(integration_client) -> None:
    tokens = await register_and_login(integration_client)
    experiences = await create_experiences(integration_client, tokens["access_token"], count=3)
    job_posting = await create_job_posting(integration_client, tokens["access_token"])

    generation = await trigger_generation(
        integration_client,
        tokens["access_token"],
        job_posting["id"],
        question_type="지원동기",
        char_limit=500,
        experience_ids=[experience["id"] for experience in experiences],
    )

    assert generation["status"] == "completed"
    assert generation["char_limit"] == 500


async def test_full_flow_char_limit_1000(integration_client) -> None:
    tokens = await register_and_login(integration_client)
    experiences = await create_experiences(integration_client, tokens["access_token"], count=3)
    job_posting = await create_job_posting(integration_client, tokens["access_token"])

    generation = await trigger_generation(
        integration_client,
        tokens["access_token"],
        job_posting["id"],
        question_type="지원동기",
        char_limit=1000,
        experience_ids=[experience["id"] for experience in experiences],
    )

    assert generation["status"] == "completed"
    assert generation["char_limit"] == 1000


async def test_generation_pipeline_metadata(integration_client) -> None:
    tokens = await register_and_login(integration_client)
    experiences = await create_experiences(integration_client, tokens["access_token"], count=3)
    job_posting = await create_job_posting(integration_client, tokens["access_token"])

    generation = await trigger_generation(
        integration_client,
        tokens["access_token"],
        job_posting["id"],
        question_type="지원동기",
        experience_ids=[experience["id"] for experience in experiences],
    )

    metadata = generation["pipeline_metadata"]
    assert isinstance(metadata, dict)
    assert "stages" in metadata
    assert "total_timing_ms" in metadata


async def test_auto_select_experiences(
    integration_client,
    db_session: AsyncSession,
) -> None:
    tokens = await register_and_login(integration_client)
    await create_experiences(integration_client, tokens["access_token"], count=5)
    job_posting = await create_job_posting(integration_client, tokens["access_token"])

    listed_response = await integration_client.get(
        "/api/v1/experiences/",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert listed_response.status_code == 200
    expected_ids = [item["id"] for item in listed_response.json()[:3]]

    generation = await trigger_generation(
        integration_client,
        tokens["access_token"],
        job_posting["id"],
        question_type="지원동기",
    )

    assert generation["status"] == "completed"

    latest_generation_result = await db_session.execute(
        select(Generation).where(Generation.id == str(generation["id"]))
    )
    latest_generation = latest_generation_result.scalar_one()
    assert latest_generation.selected_experience_ids == expected_ids


async def test_list_generations_after_multiple(integration_client) -> None:
    tokens = await register_and_login(integration_client)
    experiences = await create_experiences(integration_client, tokens["access_token"], count=3)
    job_posting = await create_job_posting(integration_client, tokens["access_token"])
    selected_ids = [experience["id"] for experience in experiences]

    first_generation = await trigger_generation(
        integration_client,
        tokens["access_token"],
        job_posting["id"],
        question_type="지원동기",
        experience_ids=selected_ids,
    )
    second_generation = await trigger_generation(
        integration_client,
        tokens["access_token"],
        job_posting["id"],
        question_type="직무역량",
        experience_ids=selected_ids,
    )
    third_generation = await trigger_generation(
        integration_client,
        tokens["access_token"],
        job_posting["id"],
        question_type="팀워크",
        experience_ids=selected_ids,
    )

    response = await integration_client.get(
        "/api/v1/generate/",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 3
    assert len(body["items"]) == 3
    assert body["items"][0]["id"] == third_generation["id"]
    assert body["items"][1]["id"] == second_generation["id"]
    assert body["items"][2]["id"] == first_generation["id"]


async def test_delete_generation_removes_record(integration_client) -> None:
    tokens = await register_and_login(integration_client)
    experiences = await create_experiences(integration_client, tokens["access_token"], count=3)
    job_posting = await create_job_posting(integration_client, tokens["access_token"])

    generation = await trigger_generation(
        integration_client,
        tokens["access_token"],
        job_posting["id"],
        question_type="지원동기",
        experience_ids=[experience["id"] for experience in experiences],
    )

    delete_response = await integration_client.delete(
        f"/api/v1/generate/{generation['id']}",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    get_response = await integration_client.get(
        f"/api/v1/generate/{generation['id']}",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )

    assert delete_response.status_code == 204
    assert get_response.status_code == 404
    assert get_response.json()["detail"] == "Generation not found"


async def test_generation_result_accessible_after_completion(integration_client) -> None:
    tokens = await register_and_login(integration_client)
    experiences = await create_experiences(integration_client, tokens["access_token"], count=3)
    job_posting = await create_job_posting(integration_client, tokens["access_token"])

    created_generation = await trigger_generation(
        integration_client,
        tokens["access_token"],
        job_posting["id"],
        question_type="지원동기",
        experience_ids=[experience["id"] for experience in experiences],
    )

    response = await integration_client.get(
        f"/api/v1/generate/{created_generation['id']}",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == created_generation["id"]
    assert body["status"] == "completed"
    assert body["result_text"] == created_generation["result_text"]
