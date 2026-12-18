"""Action plans, tasks and the approval step between the assistant's proposal and saving it."""

from collections import defaultdict
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import (
    ApprovalAlreadyDecided,
    ApprovalNotFound,
    PlanNotFound,
    TaskNotFound,
)
from app.models import (
    ActionPlan,
    Approval,
    ApprovalStatus,
    Message,
    Task,
    TaskStatus,
    utc_now,
)
from app.schemas import PlanOut, PlanProposal, TaskCreate, TaskUpdate

CREATE_PLAN = "create_plan"


# --- Approvals -----------------------------------------------------------------------


async def _pending_approval(session: AsyncSession, owner_id: int, approval_id: int) -> Approval:
    # Locked until the transaction ends, so approving twice at once only creates one plan.
    approval = await session.scalar(
        select(Approval).where(Approval.id == approval_id).with_for_update()
    )
    if approval is None or approval.owner_id != owner_id:
        raise ApprovalNotFound(approval_id)
    if approval.status != ApprovalStatus.PENDING:
        raise ApprovalAlreadyDecided(approval.status)
    return approval


async def approve(session: AsyncSession, owner_id: int, approval_id: int) -> Approval:
    """Carry out the proposal. This is the only place a proposal turns into saved data."""
    approval = await _pending_approval(session, owner_id, approval_id)
    proposal = PlanProposal.model_validate(approval.payload)

    message = await session.get(Message, approval.message_id) if approval.message_id else None
    today = utc_now().date()
    plan = ActionPlan(
        owner_id=owner_id,
        conversation_id=message.conversation_id if message else None,
        title=proposal.title,
        summary=proposal.summary,
    )
    session.add(plan)
    await session.flush()
    session.add_all(
        Task(
            owner_id=owner_id,
            plan_id=plan.id,
            position=position,
            title=step.title,
            details=step.details or None,
            due_date=today + timedelta(weeks=step.target_week),
        )
        for position, step in enumerate(proposal.steps)
    )

    approval.status = ApprovalStatus.APPROVED
    approval.plan_id = plan.id
    approval.decided_at = utc_now()
    await session.commit()
    return approval


async def reject(session: AsyncSession, owner_id: int, approval_id: int) -> Approval:
    approval = await _pending_approval(session, owner_id, approval_id)
    approval.status = ApprovalStatus.REJECTED
    approval.decided_at = utc_now()
    await session.commit()
    return approval


# --- Plans ---------------------------------------------------------------------------


async def list_plans(session: AsyncSession, owner_id: int) -> list[PlanOut]:
    plans = list(
        await session.scalars(
            select(ActionPlan)
            .where(ActionPlan.owner_id == owner_id)
            .order_by(ActionPlan.id.desc())
            .limit(100)
        )
    )
    counts: dict[int, list[int]] = defaultdict(lambda: [0, 0])
    tasks = await session.execute(
        select(Task.plan_id, Task.status).where(
            Task.owner_id == owner_id, Task.plan_id.in_([plan.id for plan in plans])
        )
    )
    for plan_id, status in tasks:
        counts[plan_id][0] += 1
        counts[plan_id][1] += status == TaskStatus.DONE

    return [
        PlanOut.model_validate(plan).model_copy(
            update={"total_tasks": counts[plan.id][0], "done_tasks": counts[plan.id][1]}
        )
        for plan in plans
    ]


async def delete_plan(session: AsyncSession, owner_id: int, plan_id: int) -> None:
    plan = await session.get(ActionPlan, plan_id)
    if plan is None or plan.owner_id != owner_id:
        raise PlanNotFound(plan_id)
    await session.delete(plan)  # Its tasks go with it.
    await session.commit()


# --- Tasks ---------------------------------------------------------------------------


async def list_tasks(session: AsyncSession, owner_id: int) -> list[Task]:
    result = await session.scalars(
        select(Task)
        .where(Task.owner_id == owner_id)
        .order_by(Task.plan_id, Task.position, Task.id)
        .limit(1000)
    )
    return list(result)


async def _get_task(session: AsyncSession, owner_id: int, task_id: int) -> Task:
    task = await session.get(Task, task_id)
    if task is None or task.owner_id != owner_id:
        raise TaskNotFound(task_id)
    return task


async def create_task(session: AsyncSession, owner_id: int, data: TaskCreate) -> Task:
    position = 0
    if data.plan_id is not None:
        plan = await session.get(ActionPlan, data.plan_id)
        if plan is None or plan.owner_id != owner_id:
            raise PlanNotFound(data.plan_id)
        last = await session.scalar(
            select(Task.position)
            .where(Task.plan_id == plan.id)
            .order_by(Task.position.desc())
            .limit(1)
        )
        position = 0 if last is None else last + 1

    task = Task(
        owner_id=owner_id,
        plan_id=data.plan_id,
        position=position,
        title=data.title,
        details=data.details or None,
        due_date=data.due_date,
    )
    session.add(task)
    await session.commit()
    return task


async def update_task(
    session: AsyncSession, owner_id: int, task_id: int, data: TaskUpdate
) -> Task:
    task = await _get_task(session, owner_id, task_id)
    changes = data.model_dump(exclude_unset=True)

    if "status" in changes and changes["status"] is None:
        del changes["status"]
    if "title" in changes and changes["title"] is None:
        del changes["title"]
    for field, value in changes.items():
        setattr(task, field, value)

    if "status" in changes:
        task.completed_at = utc_now() if task.status == TaskStatus.DONE else None
    await session.commit()
    return task


async def delete_task(session: AsyncSession, owner_id: int, task_id: int) -> None:
    await session.delete(await _get_task(session, owner_id, task_id))
    await session.commit()
