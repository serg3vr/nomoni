from uuid import UUID

from app.models.transaction import Transaction


async def _auth_headers(client) -> dict:
    register = await client.post(
        "/auth/register",
        json={"email": "audit@mail.com", "password": "secreta123", "name": "Ana"},
    )
    token = register.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


async def test_created_transaction_has_no_updated_fields(client, db_override):
    headers = await _auth_headers(client)
    response = await client.post(
        "/transactions",
        json={"amount": 2500},
        headers=headers,
    )
    assert response.status_code == 201
    txn_id = response.json()["id"]

    async with db_override() as session:
        txn = await session.get(Transaction, UUID(txn_id))
        assert txn.created_at is not None
        assert txn.updated_at is None
        assert txn.updated_by is None


async def test_noop_patch_does_not_touch_updated_fields(client, db_override):
    headers = await _auth_headers(client)
    created = await client.post(
        "/transactions", json={"amount": 2500}, headers=headers
    )
    txn_id = created.json()["id"]

    response = await client.patch(
        f"/transactions/{txn_id}", json={"amount": 2500}, headers=headers
    )
    assert response.status_code == 200

    async with db_override() as session:
        txn = await session.get(Transaction, UUID(txn_id))
        assert txn.updated_at is None
        assert txn.updated_by is None


async def test_real_patch_fills_updated_fields(client, db_override):
    headers = await _auth_headers(client)
    created = await client.post(
        "/transactions", json={"amount": 2500}, headers=headers
    )
    txn_id = created.json()["id"]

    response = await client.patch(
        f"/transactions/{txn_id}", json={"amount": 3000}, headers=headers
    )
    assert response.status_code == 200
    assert response.json()["amount"] == 3000

    async with db_override() as session:
        txn = await session.get(Transaction, UUID(txn_id))
        assert txn.updated_at is not None
        assert txn.updated_by is not None
