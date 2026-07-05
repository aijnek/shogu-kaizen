from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from app.db import get_session
from app.models import ApplicationPlan, ChildrenEstimate, OtherFacilityTransfer, Staff, StaffWage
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


@router.post("/{plan_id}/copy")
def copy_plan(plan_id: int, session: Session = Depends(get_session)) -> ApplicationPlan:
    """翌年度のプランを作成（職員名簿・設定を引き継ぎ、児童数見込・賃金明細はクリア）。"""
    src = session.get(ApplicationPlan, plan_id)
    if src is None:
        raise HTTPException(404, "申請プランが見つかりません")
    data = src.model_dump(exclude={"id", "generated_at", "application_date", "status"})
    data["fiscal_year"] = src.fiscal_year + 1
    new_plan = ApplicationPlan(**data)
    session.add(new_plan)
    session.commit()
    session.refresh(new_plan)

    for s in session.exec(select(Staff).where(Staff.plan_id == plan_id)).all():
        copied = Staff(**s.model_dump(exclude={"id", "plan_id"}), plan_id=new_plan.id)
        session.add(copied)
    session.commit()
    session.refresh(new_plan)
    return new_plan


# ---- 職員名簿 ----

@router.get("/{plan_id}/staff")
def list_staff(plan_id: int, session: Session = Depends(get_session)) -> list[Staff]:
    return list(session.exec(select(Staff).where(Staff.plan_id == plan_id)).all())


@router.put("/{plan_id}/staff")
def replace_staff(plan_id: int, staff_list: list[Staff], session: Session = Depends(get_session)) -> list[Staff]:
    """名簿の一括置換（表編集UIからの保存）。賃金明細は氏名一致で引き継ぐ。"""
    old_staff = list(session.exec(select(Staff).where(Staff.plan_id == plan_id)).all())
    old_ids = [s.id for s in old_staff]
    wages_by_name: dict[str, dict] = {}
    if old_ids:
        for w in session.exec(select(StaffWage).where(StaffWage.staff_id.in_(old_ids))).all():  # type: ignore[union-attr]
            owner = next((s for s in old_staff if s.id == w.staff_id), None)
            if owner:
                wages_by_name[owner.name] = w.model_dump(exclude={"id", "staff_id"})
            session.delete(w)
    for old in old_staff:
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
        data = wages_by_name.get(staff.name)
        if data:
            session.add(StaffWage(staff_id=staff.id, **data))
    session.commit()
    for staff in result:
        session.refresh(staff)
    return result


# ---- 賃金明細（様式4別添1、区分2フル申請用） ----

@router.get("/{plan_id}/wages")
def list_wages(plan_id: int, session: Session = Depends(get_session)) -> list[StaffWage]:
    return list(
        session.exec(
            select(StaffWage).join(Staff, Staff.id == StaffWage.staff_id).where(Staff.plan_id == plan_id)
        ).all()
    )


@router.put("/{plan_id}/wages")
def replace_wages(
    plan_id: int, wages: list[StaffWage], session: Session = Depends(get_session)
) -> list[StaffWage]:
    """賃金明細の一括置換。wages[].staff_id は当プランの職員IDであること。"""
    staff_ids = {s.id for s in session.exec(select(Staff).where(Staff.plan_id == plan_id)).all()}
    invalid = [w.staff_id for w in wages if w.staff_id not in staff_ids]
    if invalid:
        raise HTTPException(422, f"このプランに存在しない職員IDが含まれています: {invalid}")
    for old in session.exec(
        select(StaffWage).join(Staff, Staff.id == StaffWage.staff_id).where(Staff.plan_id == plan_id)
    ).all():
        session.delete(old)
    result = []
    for w in wages:
        w.id = None
        session.add(w)
        result.append(w)
    session.commit()
    for w in result:
        session.refresh(w)
    return result


# ---- 他施設への配分（様式4別添2） ----

@router.get("/{plan_id}/transfers")
def list_transfers(plan_id: int, session: Session = Depends(get_session)) -> list[OtherFacilityTransfer]:
    return list(
        session.exec(
            select(OtherFacilityTransfer).where(OtherFacilityTransfer.plan_id == plan_id)
        ).all()
    )


@router.put("/{plan_id}/transfers")
def replace_transfers(
    plan_id: int, transfers: list[OtherFacilityTransfer], session: Session = Depends(get_session)
) -> list[OtherFacilityTransfer]:
    for old in session.exec(
        select(OtherFacilityTransfer).where(OtherFacilityTransfer.plan_id == plan_id)
    ).all():
        session.delete(old)
    result = []
    for t in transfers:
        t.id = None
        t.plan_id = plan_id
        session.add(t)
        result.append(t)
    session.commit()
    for t in result:
        session.refresh(t)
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
