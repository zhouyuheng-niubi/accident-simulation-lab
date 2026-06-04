"""DeepSeek AI 智能分析 API (Thin Controller)"""
from fastapi import APIRouter, Depends
from app.models import AIAnalysisRequest, AIAnalysisResponse
from app.core.dependencies import get_ai_service
from app.services.ai_service import AIService
import logging

router = APIRouter(prefix="/api/ai", tags=["ai"])
log = logging.getLogger(__name__)

@router.post("/analyze", response_model=AIAnalysisResponse)
async def ai_analyze(req: AIAnalysisRequest, service: AIService = Depends(get_ai_service)):
    """调用 DeepSeek 进行智能分析"""
    return await service.analyze_accident(req)
