from app.models.tag import Tag
from app.models.user import User

STARTER_TAGS = ["Innecesario", "Necesario", "Obligatorio"]  # ordered by name


async def _seed_system_user_with_tags(db_override) -> None:
    """Master catalog owner, as the 0002 migration would create it."""
    async with db_override() as session:
        user = User(
            email="system@nomoni.com",
            password_hash="x",
            name="System",
            role="SYSTEM",
        )
        session.add(user)
        await session.flush()
        for name in ("Obligatorio", "Necesario", "Innecesario"):
            session.add(Tag(user_id=user.id, name=name, created_by=user.id))
        await session.commit()


async def _register(client, email: str = "tags@mail.com") -> dict:
    response = await client.post(
        "/auth/register",
        json={"email": email, "password": "secreta123", "name": "Tania"},
    )
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


async def test_register_seeds_starter_tags(client, db_override):
    await _seed_system_user_with_tags(db_override)
    headers = await _register(client)
    response = await client.get("/tags", headers=headers)
    assert response.status_code == 200
    assert [tag["name"] for tag in response.json()] == STARTER_TAGS


async def test_transaction_with_tags_roundtrip(client, db_override):
    await _seed_system_user_with_tags(db_override)
    headers = await _register(client)

    tag = (await client.post("/tags", json={"name": "Presupuesto"}, headers=headers)).json()
    created = await client.post(
        "/transactions",
        json={"amount": 1000, "tag_ids": [tag["id"]]},
        headers=headers,
    )
    assert created.status_code == 201
    assert created.json()["tags"] == [{"id": tag["id"], "name": "Presupuesto"}]

    txn_id = created.json()["id"]
    updated = await client.patch(
        f"/transactions/{txn_id}", json={"tag_ids": []}, headers=headers
    )
    assert updated.status_code == 200
    assert updated.json()["tags"] == []


async def test_deleting_tag_unlinks_transaction(client, db_override):
    await _seed_system_user_with_tags(db_override)
    headers = await _register(client)
    tag = (await client.post("/tags", json={"name": "Extra"}, headers=headers)).json()
    created = await client.post(
        "/transactions",
        json={"amount": 500, "tag_ids": [tag["id"]]},
        headers=headers,
    )
    txn_id = created.json()["id"]

    deleted = await client.delete(f"/tags/{tag['id']}", headers=headers)
    assert deleted.status_code == 204

    listed = (await client.get("/transactions", headers=headers)).json()
    assert len(listed) == 1
    assert listed[0]["id"] == txn_id
    assert listed[0]["tags"] == []


async def test_tag_duplicate_name_returns_409(client, db_override):
    await _seed_system_user_with_tags(db_override)
    headers = await _register(client)
    first = await client.post("/tags", json={"name": "Dup"}, headers=headers)
    assert first.status_code == 201
    second = await client.post("/tags", json={"name": "Dup"}, headers=headers)
    assert second.status_code == 409


async def test_transaction_rejects_other_users_tags(client, db_override):
    await _seed_system_user_with_tags(db_override)
    headers_a = await _register(client, "usera@mail.com")
    tag_a = (
        await client.post("/tags", json={"name": "De A"}, headers=headers_a)
    ).json()
    headers_b = await _register(client, "userb@mail.com")

    response = await client.post(
        "/transactions",
        json={"amount": 700, "tag_ids": [tag_a["id"]]},
        headers=headers_b,
    )
    assert response.status_code == 404
