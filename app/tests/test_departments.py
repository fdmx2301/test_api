import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_create_department(client: AsyncClient):
    response = await client.post("/departments/", json={"name": "Engineering"})
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Engineering"
    assert data["parent_id"] is None
    assert "id" in data


@pytest.mark.asyncio
async def test_create_department_trims_name(client: AsyncClient):
    response = await client.post("/departments/", json={"name": "  HR  "})
    assert response.status_code == 201
    assert response.json()["name"] == "HR"


@pytest.mark.asyncio
async def test_create_department_empty_name(client: AsyncClient):
    response = await client.post("/departments/", json={"name": "   "})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_duplicate_name_same_parent(client: AsyncClient):
    await client.post("/departments/", json={"name": "Backend"})
    response = await client.post("/departments/", json={"name": "Backend"})
    assert response.status_code == 409


@pytest.mark.asyncio
async def test_create_nested_department(client: AsyncClient):
    parent = (await client.post("/departments/", json={"name": "Tech"})).json()
    response = await client.post(
        "/departments/", json={"name": "Backend", "parent_id": parent["id"]}
    )
    assert response.status_code == 201
    assert response.json()["parent_id"] == parent["id"]


@pytest.mark.asyncio
async def test_create_department_nonexistent_parent(client: AsyncClient):
    response = await client.post(
        "/departments/", json={"name": "Ghost", "parent_id": 9999}
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_department_tree(client: AsyncClient):
    parent = (await client.post("/departments/", json={"name": "Root"})).json()
    child = (
        await client.post(
            "/departments/", json={"name": "Child", "parent_id": parent["id"]}
        )
    ).json()

    response = await client.get(f"/departments/{parent['id']}?depth=1")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == parent["id"]
    assert len(data["children"]) == 1
    assert data["children"][0]["id"] == child["id"]


@pytest.mark.asyncio
async def test_get_department_depth_zero(client: AsyncClient):
    parent = (await client.post("/departments/", json={"name": "Root"})).json()
    await client.post(
        "/departments/", json={"name": "Child", "parent_id": parent["id"]}
    )

    response = await client.get(f"/departments/{parent['id']}?depth=0")
    assert response.status_code == 200
    assert response.json()["children"] == []


@pytest.mark.asyncio
async def test_get_department_not_found(client: AsyncClient):
    response = await client.get("/departments/9999")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_create_employee(client: AsyncClient):
    dept = (await client.post("/departments/", json={"name": "Sales"})).json()
    response = await client.post(
        f"/departments/{dept['id']}/employees/",
        json={"full_name": "Alice Smith", "position": "Manager"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["full_name"] == "Alice Smith"
    assert data["department_id"] == dept["id"]


@pytest.mark.asyncio
async def test_create_employee_nonexistent_department(client: AsyncClient):
    response = await client.post(
        "/departments/9999/employees/",
        json={"full_name": "Bob", "position": "Dev"},
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_employees_included_in_tree(client: AsyncClient):
    dept = (await client.post("/departments/", json={"name": "Dev"})).json()
    await client.post(
        f"/departments/{dept['id']}/employees/",
        json={"full_name": "Charlie", "position": "Engineer"},
    )

    response = await client.get(f"/departments/{dept['id']}?include_employees=true")
    assert response.status_code == 200
    employees = response.json()["employees"]
    assert len(employees) == 1
    assert employees[0]["full_name"] == "Charlie"


@pytest.mark.asyncio
async def test_employees_excluded_from_tree(client: AsyncClient):
    dept = (await client.post("/departments/", json={"name": "Ops"})).json()
    await client.post(
        f"/departments/{dept['id']}/employees/",
        json={"full_name": "Dave", "position": "SRE"},
    )

    response = await client.get(f"/departments/{dept['id']}?include_employees=false")
    assert response.status_code == 200
    assert response.json()["employees"] == []


@pytest.mark.asyncio
async def test_update_department_name(client: AsyncClient):
    dept = (await client.post("/departments/", json={"name": "Old Name"})).json()
    response = await client.patch(
        f"/departments/{dept['id']}", json={"name": "New Name"}
    )
    assert response.status_code == 200
    assert response.json()["name"] == "New Name"


@pytest.mark.asyncio
async def test_move_department(client: AsyncClient):
    parent_a = (await client.post("/departments/", json={"name": "ParentA"})).json()
    parent_b = (await client.post("/departments/", json={"name": "ParentB"})).json()
    child = (
        await client.post(
            "/departments/", json={"name": "Child", "parent_id": parent_a["id"]}
        )
    ).json()

    response = await client.patch(
        f"/departments/{child['id']}", json={"parent_id": parent_b["id"]}
    )
    assert response.status_code == 200
    assert response.json()["parent_id"] == parent_b["id"]


@pytest.mark.asyncio
async def test_self_parent_cycle(client: AsyncClient):
    dept = (await client.post("/departments/", json={"name": "Solo"})).json()
    response = await client.patch(
        f"/departments/{dept['id']}", json={"parent_id": dept["id"]}
    )
    assert response.status_code == 409


@pytest.mark.asyncio
async def test_subtree_cycle_prevention(client: AsyncClient):
    parent = (await client.post("/departments/", json={"name": "Parent"})).json()
    child = (
        await client.post(
            "/departments/", json={"name": "Child", "parent_id": parent["id"]}
        )
    ).json()

    # Try to make parent a child of its own child
    response = await client.patch(
        f"/departments/{parent['id']}", json={"parent_id": child["id"]}
    )
    assert response.status_code == 409


@pytest.mark.asyncio
async def test_delete_cascade(client: AsyncClient):
    dept = (await client.post("/departments/", json={"name": "ToDelete"})).json()
    await client.post(
        f"/departments/{dept['id']}/employees/",
        json={"full_name": "Eve", "position": "Tester"},
    )

    response = await client.delete(f"/departments/{dept['id']}?mode=cascade")
    assert response.status_code == 204

    get_response = await client.get(f"/departments/{dept['id']}")
    assert get_response.status_code == 404


@pytest.mark.asyncio
async def test_delete_reassign(client: AsyncClient):
    source = (await client.post("/departments/", json={"name": "Source"})).json()
    target = (await client.post("/departments/", json={"name": "Target"})).json()
    await client.post(
        f"/departments/{source['id']}/employees/",
        json={"full_name": "Frank", "position": "Dev"},
    )

    response = await client.delete(
        f"/departments/{source['id']}?mode=reassign&reassign_to_department_id={target['id']}"
    )
    assert response.status_code == 204

    target_data = (
        await client.get(f"/departments/{target['id']}?include_employees=true")
    ).json()
    names = [e["full_name"] for e in target_data["employees"]]
    assert "Frank" in names


@pytest.mark.asyncio
async def test_delete_reassign_without_target(client: AsyncClient):
    dept = (await client.post("/departments/", json={"name": "Orphan"})).json()
    response = await client.delete(f"/departments/{dept['id']}?mode=reassign")
    assert response.status_code == 409
