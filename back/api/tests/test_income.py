from app.models.category import Category
from app.models.tag import Tag
from app.models.user import User
from app.models.wallet import Wallet

MASTER_CATEGORIES = ("Comida", "Transporte", "Hogar", "Ocio", "Salud", "Otros")
MASTER_WALLETS = ("Efectivo", "PayPal", "Tarjeta de crédito")


async def _seed_system_user(db_override) -> None:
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
        for name in MASTER_CATEGORIES:
            session.add(
                Category(
                    user_id=user.id,
                    name=name,
                    type="EXPENSE",
                    is_system=True,
                    created_by=user.id,
                )
            )
        for name in MASTER_WALLETS:
            session.add(
                Wallet(
                    user_id=user.id,
                    name=name,
                    type="CASH",
                    is_system=True,
                    created_by=user.id,
                )
            )
        for name in ("Obligatorio", "Necesario", "Innecesario"):
            session.add(Tag(user_id=user.id, name=name, created_by=user.id))
        await session.commit()


async def _register(client, email: str = "income@mail.com") -> dict:
    register = await client.post(
        "/auth/register",
        json={"email": email, "password": "secreta123", "name": "Ivan"},
    )
    return {"Authorization": f"Bearer {register.json()['access_token']}"}


async def _first_wallet_id(client, headers) -> str:
    wallets = (await client.get("/wallets", headers=headers)).json()
    return wallets[0]["id"]


async def test_income_transaction_created(client):
    headers = await _register(client)
    created = await client.post(
        "/transactions",
        json={"amount": 50000, "type": "INCOME", "note": "Sueldo"},
        headers=headers,
    )
    assert created.status_code == 201
    body = created.json()
    assert body["type"] == "INCOME"
    assert body["category_id"] is None


async def test_income_rejects_category(client):
    headers = await _register(client)
    category = (
        await client.post("/categories", json={"name": "Comida"}, headers=headers)
    ).json()
    created = await client.post(
        "/transactions",
        json={"amount": 100, "type": "INCOME", "category_id": category["id"]},
        headers=headers,
    )
    # income never carries a category: the server drops it
    assert created.status_code == 201
    assert created.json()["category_id"] is None


async def test_invalid_type_returns_400(client):
    headers = await _register(client)
    created = await client.post(
        "/transactions",
        json={"amount": 100, "type": "TRANSFER"},
        headers=headers,
    )
    assert created.status_code == 400


async def test_balance_counts_income_and_expense(client, db_override):
    await _seed_system_user(db_override)
    headers = await _register(client)
    wallet_id = await _first_wallet_id(client, headers)
    await client.post(
        "/transactions",
        json={"amount": 50000, "type": "INCOME", "wallet_id": wallet_id},
        headers=headers,
    )
    await client.post(
        "/transactions",
        json={"amount": 20000, "type": "EXPENSE", "wallet_id": wallet_id},
        headers=headers,
    )
    balances = (await client.get("/wallets/balances", headers=headers)).json()
    target = next(b for b in balances if b["id"] == wallet_id)
    assert target["balance"] == 30000  # 0 initial + 50.00 income - 20.00 spent


async def test_switching_to_income_clears_category(client):
    headers = await _register(client)
    category = (
        await client.post("/categories", json={"name": "Comida"}, headers=headers)
    ).json()
    created = await client.post(
        "/transactions",
        json={"amount": 1000, "category_id": category["id"]},
        headers=headers,
    )
    txn_id = created.json()["id"]
    updated = await client.patch(
        f"/transactions/{txn_id}", json={"type": "INCOME"}, headers=headers
    )
    assert updated.status_code == 200
    assert updated.json()["type"] == "INCOME"
    assert updated.json()["category_id"] is None
