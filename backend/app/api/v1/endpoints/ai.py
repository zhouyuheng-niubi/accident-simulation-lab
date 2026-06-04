from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, List
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

class AIAnalysisRequest(BaseModel):
    """AI分析请求模型"""
    accident_type: str = "fire"
    chemical_type: str = "benzene"
    leak_amount: int = 1000
    weather_condition: str = "sunny"
    wind_speed: float = 5.0

class AIAnalysisResponse(BaseModel):
    """AI分析响应模型"""
    analysis_id: str
    risk_level: str
    impact_radius: int
    emergency_measures: List[str]
    evacuation_advice: str
    confidence_level: float

@router.post("/analyze", response_model=AIAnalysisResponse)
async def analyze_scenario(request: AIAnalysisRequest):
    """AI智能分析事故场景"""
    try:
        # 这里应该调用AI服务
        # 暂时返回模拟分析结果
        analysis_id = f"analysis_{hash(str(request.dict())) % 10000}"
        
        # 基于规则的简单分析
        risk_rules = {
            ("fire", "benzene"): {"risk": "高", "radius": 200},
            ("explosion", "lng"): {"risk": "极高", "radius": 500},
            ("gas_leak", "chlorine"): {"risk": "极高", "radius": 400},
        }
        
        key = (request.accident_type, request.chemical_type)
        rule = risk_rules.get(key, {"risk": "中等", "radius": 150})
        
        # 根据泄漏量调整
        if request.leak_amount > 5000:
            rule["risk"] = "极高" if rule["risk"] != "极高" else "极高"
            rule["radius"] = int(rule["radius"] * 1.5)
        
        emergency_measures = [
            "立即启动应急预案",
            "疏散影响区域人员",
            "联系专业救援队伍",
            "进行环境监测"
        ]
        
        evacuation_advice = f"建议疏散半径{rule['radius']}米内所有人员"
        
        return AIAnalysisResponse(
            analysis_id=analysis_id,
            risk_level=rule["risk"],
            impact_radius=rule["radius"],
            emergency_measures=emergency_measures,
            evacuation_advice=evacuation_advice,
            confidence_level=0.85
        )
        
    except Exception as e:
        logger.error(f"AI分析失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/analysis/{analysis_id}")
async def get_analysis_result(analysis_id: str):
    """获取AI分析结果"""
    try:
        return {
            "analysis_id": analysis_id,
            "status": "completed",
            "result": {
                "risk_level": "高",
                "impact_radius": 200,
                "casualty_risk": "根据泄漏量和影响半径评估",
                "environmental_impact": "需要环境监测和评估",
                "emergency_measures": [
                    "立即启动应急预案",
                    "疏散影响区域人员",
                    "联系专业救援队伍",
                    "进行环境监测"
                ],
                "evacuation_advice": "建议疏散半径200米内所有人员",
                "resource_requirements": "消防车、救护车、环境监测设备",
                "prevention_measures": [
                    "定期设备检查",
                    "加强安全培训",
                    "完善监测系统",
                    "制定详细预案"
                ],
                "estimated_duration": "30-60分钟",
                "confidence_level": 0.85
            }
        }
    except Exception as e:
        logger.error(f"获取分析结果失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/knowledge/chemicals")
async def get_chemicals_knowledge():
    """获取化学品知识库"""
    try:
        return {
            "chemicals": {
                "benzene": {
                    "name": "苯",
                    "properties": {
                        "molecular_weight": 78.11,
                        "boiling_point": 80.1,
                        "flash_point": -11,
                        "toxicity": "high",
                        "explosion_limit": "1.2-8.0%"
                    }
                },
                "chlorine": {
                    "name": "氯气",
                    "properties": {
                        "molecular_weight": 70.90,
                        "boiling_point": -34.6,
                        "toxicity": "extreme",
                        "density": 2.95,
                        "IDLH": "10ppm"
                    }
                },
                "ammonia": {
                    "name": "氨气",
                    "properties": {
                        "molecular_weight": 17.03,
                        "boiling_point": -33.34,
                        "toxicity": "high",
                        "explosion_limit": "15-28%"
                    }
                },
                "lng": {
                    "name": "液化天然气",
                    "properties": {
                        "main_component": "methane",
                        "boiling_point": -161.5,
                        "explosion_limit": "5-15%",
                        "density": 0.45
                    }
                }
            }
        }
    except Exception as e:
        logger.error(f"获取化学品知识库失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/knowledge/accident_types")
async def get_accident_types_knowledge():
    """获取事故类型知识库"""
    try:
        return {
            "accident_types": {
                "fire": {
                    "name": "火灾事故",
                    "risk_factors": ["点火源", "可燃物", "氧气"],
                    "control_measures": ["切断燃料", "灭火", "疏散"],
                    "evacuation_radius": 200
                },
                "explosion": {
                    "name": "爆炸事故",
                    "risk_factors": ["可燃气体", "密闭空间", "点火源"],
                    "control_measures": ["紧急停工", "全面疏散", "专业救援"],
                    "evacuation_radius": 500
                },
                "gas_leak": {
                    "name": "毒气泄漏",
                    "risk_factors": ["设备损坏", "操作失误", "腐蚀"],
                    "control_measures": ["通风", "堵漏", "防护"],
                    "evacuation_radius": 300
                }
            }
        }
    except Exception as e:
        logger.error(f"获取事故类型知识库失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))
