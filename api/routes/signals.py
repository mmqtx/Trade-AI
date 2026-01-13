"""Signal-related endpoints."""
from fastapi import APIRouter, Depends, HTTPException
from typing import List

from api.dependencies import get_signal_detection_agent, get_risk_management_agent
from schemas.common import Signal, RiskAssessment

router = APIRouter()


@router.post("/detect", response_model=List[Signal])
async def detect_signals(signal_agent=Depends(get_signal_detection_agent)):
    """Trigger signal detection."""
    try:
        signals = await signal_agent.execute()
        return signals
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/assess-risk", response_model=RiskAssessment)
async def assess_risk(signal: Signal, risk_agent=Depends(get_risk_management_agent)):
    """Assess risk for a signal."""
    try:
        assessment = await risk_agent.execute(input_data=signal)
        return assessment
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
