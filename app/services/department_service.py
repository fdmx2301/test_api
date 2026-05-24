import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.enums import DeleteMode
from app.core.exceptions import ConflictError, NotFoundError
from app.models.department import Department
from app.repositories.department import DepartmentRepository
from app.repositories.employee import EmployeeRepository
from app.schemas.department import DepartmentResponse, DepartmentTree
from app.schemas.employee import EmployeeCreate, EmployeeResponse
from app.utils.tree import build_department_tree

logger = logging.getLogger(__name__)


class DepartmentService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.dept_repo = DepartmentRepository(session)
        self.emp_repo = EmployeeRepository(session)

    async def create_department(
        self, name: str, parent_id: int | None
    ) -> DepartmentResponse:
        if parent_id is not None:
            parent = await self.dept_repo.get_by_id(parent_id)
            if parent is None:
                raise NotFoundError(f"Parent department {parent_id} not found")

        if await self.dept_repo.name_exists_under_parent(name, parent_id):
            raise ConflictError(
                f"Department '{name}' already exists under parent {parent_id}"
            )

        async with self.session.begin_nested():
            dept = await self.dept_repo.create(name, parent_id)

        await self.session.commit()
        logger.info("Created department id=%d name=%s", dept.id, dept.name)
        return DepartmentResponse.model_validate(dept)

    async def create_employee(
        self, department_id: int, data: EmployeeCreate
    ) -> EmployeeResponse:
        dept = await self.dept_repo.get_by_id(department_id)
        if dept is None:
            raise NotFoundError(f"Department {department_id} not found")

        async with self.session.begin_nested():
            emp = await self.emp_repo.create(
                department_id=department_id,
                full_name=data.full_name,
                position=data.position,
                hired_at=data.hired_at,
            )

        await self.session.commit()
        logger.info("Created employee id=%d in department id=%d", emp.id, department_id)
        return EmployeeResponse.model_validate(emp)

    async def get_department_tree(
        self,
        department_id: int,
        depth: int,
        include_employees: bool,
        sort_employees_by: str = "created_at",
    ) -> DepartmentTree:
        if depth < 0:
            depth = 0
        if depth > settings.MAX_DEPTH:
            depth = settings.MAX_DEPTH

        dept = await self.dept_repo.get_by_id(department_id)
        if dept is None:
            raise NotFoundError(f"Department {department_id} not found")

        return await build_department_tree(
            self.session, dept, depth, include_employees, sort_employees_by
        )

    async def update_department(
        self,
        department_id: int,
        name: str | None,
        parent_id: int | None,
        update_parent: bool,
    ) -> DepartmentResponse:
        dept = await self.dept_repo.get_by_id(department_id)
        if dept is None:
            raise NotFoundError(f"Department {department_id} not found")

        if update_parent:
            await self._validate_parent_change(dept, parent_id)

        effective_parent = parent_id if update_parent else dept.parent_id
        effective_name = name if name is not None else dept.name

        if await self.dept_repo.name_exists_under_parent(
            effective_name, effective_parent, exclude_id=department_id
        ):
            raise ConflictError(
                f"Department '{effective_name}' already exists under parent {effective_parent}"
            )

        async with self.session.begin_nested():
            updated = await self.dept_repo.update(dept, name, parent_id, update_parent)

        await self.session.commit()
        logger.info("Updated department id=%d", department_id)
        return DepartmentResponse.model_validate(updated)

    async def _validate_parent_change(
        self, dept: Department, new_parent_id: int | None
    ) -> None:
        logger.debug(
            "Validating parent change: dept_id=%d new_parent_id=%s",
            dept.id, new_parent_id
        )

        if new_parent_id is None:
            logger.debug("No new parent id provided, skipping validation")
            return

        if new_parent_id == dept.id:
            raise ConflictError("Department cannot be its own parent")

        new_parent = await self.dept_repo.get_by_id(new_parent_id)
        if new_parent is None:
            raise NotFoundError(f"Parent department {new_parent_id} not found")

        descendants = await self.dept_repo.get_all_descendant_ids(dept.id)
        if new_parent_id in descendants:
            raise ConflictError(
                "Moving department would create a cycle in the hierarchy"
            )

    async def delete_department(
        self,
        department_id: int,
        mode: DeleteMode,
        reassign_to_department_id: int | None,
    ) -> None:
        dept = await self.dept_repo.get_by_id(department_id)
        if dept is None:
            raise NotFoundError(f"Department {department_id} not found")

        if mode == DeleteMode.REASSIGN:
            if reassign_to_department_id is None:
                raise ConflictError(
                    "reassign_to_department_id is required for mode=reassign"
                )

            target = await self.dept_repo.get_by_id(reassign_to_department_id)
            if target is None:
                raise NotFoundError(
                    f"Target department {reassign_to_department_id} not found"
                )

            async with self.session.begin_nested():
                await self.emp_repo.reassign_employees(
                    department_id, reassign_to_department_id
                )
                await self.dept_repo.delete(dept)

        elif mode == DeleteMode.CASCADE:
            async with self.session.begin_nested():
                await self.dept_repo.delete(dept)

        else:
            raise ConflictError(f"Unknown mode '{mode}'. Use 'cascade' or 'reassign'")

        await self.session.commit()
        logger.info(
            "Deleted department id=%d mode=%s", department_id, mode
        )
