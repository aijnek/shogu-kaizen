from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from app.db import get_session
from app.models import ApplicationPlan, ChildrenEstimate, Staff
from app.models.application import ApplicationPlanBase

router = APIRouter(prefix="/api/plans", tags=["plans"])


@router.get("")
def list_plans(session: Session = Depends(get_session)) -> list[ApplicationPlan]:
    return list(session.exec(select(ApplicationPlan)).all())


@router.post("")
def create_plan(data: ApplicationPlanBase, session: Session = Depends(get_session)) -> ApplicationPlan:
    plan = ApplicationPlan(**data.model_dump())
    session.add(plan)
    session.commit()
    session.refresh(plan)
    return plan


@router.get("/{plan_id}")
def get_plan(plan_id: int, session: Session = Depends(get_session)) -> ApplicationPlan:
    plan = session.get(ApplicationPlan, plan_id)
    if plan is None:
        raise HTTPException(404, "申請プランが見つかりません")
    return plan


@router.put("/{plan_id}")
def update_plan(plan_id: int, data: ApplicationPlanBase, session: Session = Depends(get_session)) -> ApplicationPlan:
    plan = session.get(ApplicationPlan, plan_id)
    if plan is None:
        raise HTTPException(404, "申請プランが見つかりません")
    for key, value in data.model_dump().items():
        setattr(plan, key, value)
    session.add(plan)
    session.commit()
    session.refresh(plan)
    return plan


# ---- 職員名簿 ----

@router.get("/{plan_id}/staff")
def list_staff(plan_id: int, session: Session = Depends(get_session)) -> list[Staff]:
    return list(session.exec(select(Staff).where(Staff.plan_id == plan_id)).all())


@router.put("/{plan_id}/staff")
def replace_staff(plan_id: int, staff_list: list[Staff], session: Session = Depends(get_session)) -> list[Staff]:
    """名簿の一括置換（表編集UIからの保存）。"""
    for old in session.exec(select(Staff).where(Staff.plan_id == plan_id)).all():
        session.delete(old)
    result = []
    for staff in staff_list:
        staff.id = None
        staff.plan_id = plan_id
        session.add(staff)
        result.append(staff)
    session.commit()
    for staff in result:
        session.refresh(staff)
    return result


# ---- 児童数見込 ----

@router.get("/{plan_id}/children")
def list_children(plan_id: int, session: Session = Depends(get_session)) -> list[ChildrenEstimate]:
    return list(session.exec(select(ChildrenEstimate).where(ChildrenEstimate.plan_id == plan_id)).all())


@router.put("/{plan_id}/children")
def replace_children(
    plan_id: int, estimates: list[ChildrenEstimate], session: Session = Depends(get_session)
) -> list[ChildrenEstimate]:
    for old in session.exec(select(ChildrenEstimate).where(ChildrenEstimate.plan_id == plan_id)).all():
        session.delete(old)
    result = []
    for est in estimates:
        est.id = None
        est.plan_id = plan_id
        session.add(est)
        result.append(est)
    session.commit()
    for est in result:
        session.refresh(est)
    return result
