import json
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from rankai.database import get_db
from rankai.models.analysis import AnalysisJob
from rankai.services.report_generator import generate_json_report, generate_pdf_report

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/{job_id}/json")
async def download_json(job_id: str, db: AsyncSession = Depends(get_db)):
    job = await db.get(AnalysisJob, job_id)
    if not job or job.status != "complete" or not job.results_json:
        raise HTTPException(status_code=404, detail="Report not found or analysis incomplete")

    results = json.loads(job.results_json)
    report_bytes = generate_json_report(results)

    return Response(
        content=report_bytes,
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="rankai-report-{job_id[:8]}.json"'},
    )


@router.get("/{job_id}/pdf")
async def download_pdf(job_id: str, db: AsyncSession = Depends(get_db)):
    job = await db.get(AnalysisJob, job_id)
    if not job or job.status != "complete" or not job.results_json:
        raise HTTPException(status_code=404, detail="Report not found or analysis incomplete")

    results = json.loads(job.results_json)
    try:
        pdf_bytes = generate_pdf_report(results)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF generation failed: {str(e)}")

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="rankai-report-{job_id[:8]}.pdf"'},
    )
