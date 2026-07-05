from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from app.db import get_session
from app.models import Facility

router = APIRouter(prefix="/api/facilities", tags=["facilities"])


@router.get("")
def list_facilities(session: Session = Depends(get_session)) -> list[Facility]:
    return list(session.exec(select(Facility)).all())


@router.post("")
def create_facility(facility: Facility, session: Session = Depends(get_session)) -> Facility:
    facility.id = None
    session.add(facility)
    session.commit()
    session.refresh(facility)
    return facility


@router.get("/{facility_id}")
def get_facility(facility_id: int, session: Session = Depends(get_session)) -> Facility:
    facility = session.get(Facility, facility_id)
    if facility is None:
        raise HTTPException(404, "施設が見つかりません")
    return facility


@router.put("/{facility_id}")
def update_facility(facility_id: int, data: Facility, session: Session = Depends(get_session)) -> Facility:
    facility = session.get(Facility, facility_id)
    if facility is None:
        raise HTTPException(404, "施設が見つかりません")
    for key, value in data.model_dump(exclude={"id"}).items():
        setattr(facility, key, value)
    session.add(facility)
    session.commit()
    session.refresh(facility)
    return facility
