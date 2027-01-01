from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AnalysisResult, Conversation
from app.schemas import AnalysisCreate, AnalysisOut
from app.services.result_generator import generate_result

router = APIRouter(prefix="/api/analysis", tags=["Analysis"])


@router.post("/results", response_model=AnalysisOut)
def create_analysis(
    data: AnalysisCreate,
    db: Session = Depends(get_db)
):
    if data.conversation_id is not None:
        conversation = db.get(Conversation, data.conversation_id)

        if conversation is None:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found"
            )

    result_data = data.model_dump()
    generated = generate_result(result_data)

    result = AnalysisResult(
        **result_data,
        status=generated["status"],
        result_text=generated["result_text"]
    )

    db.add(result)
    db.commit()
    db.refresh(result)

    return result


@router.get("/results", response_model=list[AnalysisOut])
def get_analysis_results(
    db: Session = Depends(get_db)
):
    return db.query(AnalysisResult).order_by(
        AnalysisResult.created_at.desc()
    ).all()


@router.get("/results/{result_id}", response_model=AnalysisOut)
def get_analysis_result(
    result_id: int,
    db: Session = Depends(get_db)
):
    result = db.get(AnalysisResult, result_id)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Analysis result not found"
        )

    return result
