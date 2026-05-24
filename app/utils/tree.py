from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.department import Department
from app.models.employee import Employee
from app.schemas.department import DepartmentTree
from app.schemas.employee import EmployeeResponse


async def build_department_tree(
    session: AsyncSession,
    department: Department,
    depth: int,
    include_employees: bool,
    sort_employees_by: str = "created_at",
) -> DepartmentTree:
    employees: list[EmployeeResponse] = []

    if include_employees:
        result = await session.execute(
            select(Employee)
            .where(Employee.department_id == department.id)
            .order_by(
                Employee.full_name
                if sort_employees_by == "full_name"
                else Employee.created_at
            )
        )
        employees = [EmployeeResponse.model_validate(e) for e in result.scalars().all()]

    children: list[DepartmentTree] = []

    if depth > 0:
        result = await session.execute(
            select(Department).where(Department.parent_id == department.id)
        )
        child_depts = result.scalars().all()
        for child in child_depts:
            child_tree = await build_department_tree(
                session, child, depth - 1, include_employees, sort_employees_by
            )
            children.append(child_tree)

    return DepartmentTree(
        id=department.id,
        name=department.name,
        parent_id=department.parent_id,
        created_at=department.created_at,
        employees=employees,
        children=children,
    )
