from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.department import Department


class DepartmentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, department_id: int) -> Department | None:
        result = await self.session.execute(
            select(Department).where(Department.id == department_id)
        )
        return result.scalar_one_or_none()

    async def get_by_id_with_employees(self, department_id: int) -> Department | None:
        result = await self.session.execute(
            select(Department)
            .options(selectinload(Department.employees))
            .where(Department.id == department_id)
        )
        return result.scalar_one_or_none()

    async def get_children(self, parent_id: int) -> list[Department]:
        result = await self.session.execute(
            select(Department).where(Department.parent_id == parent_id)
        )
        return list(result.scalars().all())

    async def name_exists_under_parent(
        self, name: str, parent_id: int | None, exclude_id: int | None = None
    ) -> bool:
        stmt = select(Department).where(
            Department.name == name,
            Department.parent_id == parent_id,
        )
        if exclude_id is not None:
            stmt = stmt.where(Department.id != exclude_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none() is not None

    async def get_all_descendant_ids(self, department_id: int) -> set[int]:
        visited: set[int] = set()
        queue = [department_id]
        while queue:
            current_id = queue.pop()
            if current_id in visited:
                continue
            visited.add(current_id)
            children = await self.get_children(current_id)
            queue.extend(c.id for c in children)
        return visited

    async def create(self, name: str, parent_id: int | None) -> Department:
        dept = Department(name=name, parent_id=parent_id)
        self.session.add(dept)
        await self.session.flush()
        await self.session.refresh(dept)
        return dept

    async def update(
        self,
        department: Department,
        name: str | None,
        parent_id: int | None,
        update_parent: bool,
    ) -> Department:
        if name is not None:
            department.name = name
        if update_parent:
            department.parent_id = parent_id
        await self.session.flush()
        await self.session.refresh(department)
        return department

    async def delete(self, department: Department) -> None:
        await self.session.delete(department)
        await self.session.flush()
