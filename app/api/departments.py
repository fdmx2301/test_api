from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.enums import DeleteMode
from app.schemas.department import (
    DepartmentCreate,
    DepartmentResponse,
    DepartmentTree,
    DepartmentUpdate,
)
from app.schemas.employee import EmployeeCreate, EmployeeResponse
from app.services.department_service import DepartmentService

router = APIRouter(prefix="/departments", tags=["departments"])


def get_service(session: AsyncSession = Depends(get_db)) -> DepartmentService:
    return DepartmentService(session)


@router.post("/", response_model=DepartmentResponse, status_code=status.HTTP_201_CREATED)
async def create_department(
    body: DepartmentCreate,
    service: DepartmentService = Depends(get_service),
) -> DepartmentResponse:
    return await service.create_department(name=body.name, parent_id=body.parent_id)


@router.post(
    "/{department_id}/employees/",
    response_model=EmployeeResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_employee(
    department_id: int,
    body: EmployeeCreate,
    service: DepartmentService = Depends(get_service),
) -> EmployeeResponse:
    return await service.create_employee(department_id=department_id, data=body)


@router.get("/{department_id}", response_model=DepartmentTree)
async def get_department(
    department_id: int,
    depth: Annotated[int, Query(ge=0, le=settings.MAX_DEPTH)] = 1,
    include_employees: bool = True,
    sort_employees_by: Annotated[str, Query(pattern="^(created_at|full_name)$")] = "created_at",
    service: DepartmentService = Depends(get_service),
) -> DepartmentTree:
    return await service.get_department_tree(
        department_id=department_id,
        depth=depth,
        include_employees=include_employees,
        sort_employees_by=sort_employees_by,
    )


@router.patch("/{department_id}", response_model=DepartmentResponse)
async def update_department(
    department_id: int,
    body: DepartmentUpdate,
    service: DepartmentService = Depends(get_service),
) -> DepartmentResponse:
    update_parent = "parent_id" in body.model_fields_set
    return await service.update_department(
        department_id=department_id,
        name=body.name,
        parent_id=body.parent_id,
        update_parent=update_parent,
    )


@router.delete("/{department_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_department(
    department_id: int,
    mode: DeleteMode,
    reassign_to_department_id: int | None = None,
    service: DepartmentService = Depends(get_service),
) -> None:
    await service.delete_department(
        department_id=department_id,
        mode=mode,
        reassign_to_department_id=reassign_to_department_id,
    )