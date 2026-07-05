from datetime import date
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlmodel import Session

from app.config import settings
from app.db import get_session
from app.excel.generator import generate_workbook, output_filename, workbook_bytes
from app.excel.writer import TemplateViolation
from app.models import ApplicationPlan
from app.services.context_builder import PlanNotReady, build_context
from app.services.validation import validate_plan

router = APIRouter(prefix="/api/plans", tags=["export"])


@router.post("/{plan_id}/export")
def export_plan(plan_id: int, session: Session = Depends(get_session)) -> Response:
    """様式Excelを生成してダウンロードさせる。"""
    plan = session.get(ApplicationPlan, plan_id)
    if plan is None:
        raise HTTPException(404, "申請プランが見つかりません")

    issues = validate_plan(session, plan)
    blocking = [i for i in issues if i["field"] != "kubun2_route"]
    if blocking:
        raise HTTPException(422, {"message": "入力に不備があります", "issues": blocking})

    try:
        ctx = build_context(session, plan)
        wb, _ = generate_workbook(ctx)
        data = workbook_bytes(wb)
    except (PlanNotReady, TemplateViolation) as e:
        raise HTTPException(422, str(e)) from e

    plan.generated_at = date.today()
    session.add(plan)
    session.commit()

    filename = output_filename(ctx)
    # ローカル運用時の控えとして data/output にも保存
    try:
        settings.output_dir.mkdir(parents=True, exist_ok=True)
        (settings.output_dir / filename).write_bytes(data)
    except OSError:
        pass  # 保存失敗はダウンロード自体には影響させない

    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}"},
    )
