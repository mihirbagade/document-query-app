from fastapi import APIRouter, status

from app.auth import CurrentUser
from app.database import SessionDep
from app.models import Approval, Profile, Task
from app.schemas import (
    ApprovalOut,
    ErrorResponse,
    PlanOut,
    ProfileIn,
    ProfileOut,
    TaskCreate,
    TaskOut,
    TaskUpdate,
)
from app.services import planning, profiles

router = APIRouter(tags=["planning"])


def _errors(*codes: int) -> dict:
    return {code: {"model": ErrorResponse} for code in codes}


@router.get("/profile", response_model=ProfileOut)
async def get_profile(session: SessionDep, user: CurrentUser) -> Profile:
    return await profiles.get_profile(session, user.id)


@router.put("/profile", response_model=ProfileOut)
async def save_profile(payload: ProfileIn, session: SessionDep, user: CurrentUser) -> Profile:
    """Replace the profile. Fields you leave out or send blank are cleared."""
    return await profiles.save_profile(session, user.id, payload)


@router.post("/approvals/{approval_id}/approve", response_model=ApprovalOut, responses=_errors(404, 409))
async def approve(approval_id: int, session: SessionDep, user: CurrentUser) -> Approval:
    """Approve a plan the assistant proposed. This creates the plan and its tasks."""
    return await planning.approve(session, user.id, approval_id)


@router.post("/approvals/{approval_id}/reject", response_model=ApprovalOut, responses=_errors(404, 409))
async def reject(approval_id: int, session: SessionDep, user: CurrentUser) -> Approval:
    """Dismiss a proposal. Nothing is saved."""
    return await planning.reject(session, user.id, approval_id)


@router.get("/plans", response_model=list[PlanOut])
async def list_plans(session: SessionDep, user: CurrentUser) -> list[PlanOut]:
    return await planning.list_plans(session, user.id)


@router.delete("/plans/{plan_id}", status_code=status.HTTP_204_NO_CONTENT, responses=_errors(404))
async def delete_plan(plan_id: int, session: SessionDep, user: CurrentUser) -> None:
    """Delete a plan and its tasks."""
    await planning.delete_plan(session, user.id, plan_id)


@router.get("/tasks", response_model=list[TaskOut])
async def list_tasks(session: SessionDep, user: CurrentUser) -> list[Task]:
    """All your tasks: plan steps in plan order, then tasks that belong to no plan."""
    return await planning.list_tasks(session, user.id)


@router.post(
    "/tasks", response_model=TaskOut, status_code=status.HTTP_201_CREATED, responses=_errors(404)
)
async def create_task(payload: TaskCreate, session: SessionDep, user: CurrentUser) -> Task:
    return await planning.create_task(session, user.id, payload)


@router.patch("/tasks/{task_id}", response_model=TaskOut, responses=_errors(404))
async def update_task(
    task_id: int, payload: TaskUpdate, session: SessionDep, user: CurrentUser
) -> Task:
    return await planning.update_task(session, user.id, task_id, payload)


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT, responses=_errors(404))
async def delete_task(task_id: int, session: SessionDep, user: CurrentUser) -> None:
    await planning.delete_task(session, user.id, task_id)
