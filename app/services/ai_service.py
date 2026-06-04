"""AI 分析业务逻辑服务 (AI Service)"""
import httpx
import json
import logging
from app.models import AIAnalysisRequest, AIAnalysisResponse
from app.core.config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL
from app.engine.consequence import get_chemical

log = logging.getLogger(__name__)

SYSTEM_PROMPT = """你是一位资深化工安全专家，拥有20年事故分析和应急处置经验。
请根据用户提供的事故场景信息，输出**严格JSON**（不要多余文字），字段如下：
{
  "risk_level": "低/中/高/极高",
  "summary": "一段话概述事故态势",
  "emergency_measures": ["措施1","措施2",...],
  "evacuation_advice": "疏散建议",
  "resource_needs": ["资源1","资源2",...],
  "prevention": ["预防措施1",...],
  "estimated_duration": "预计处置时长",
  "confidence": 0.0~1.0
}"""

def get_wind_direction_description(direction: float) -> str:
    """将风向角度转换为中文描述"""
    directions = [
        ("北风", 348.75, 11.25),
        ("东北风", 11.25, 33.75),
        ("东风", 33.75, 56.25),
        ("东南风", 56.25, 78.75),
        ("南风", 78.75, 101.25),
        ("西南风", 101.25, 123.75),
        ("西风", 123.75, 146.25),
        ("西北风", 146.25, 168.75),
        ("北风", 168.75, 191.25),
        ("东北风", 191.25, 213.75),
        ("东风", 213.75, 236.25),
        ("东南风", 236.25, 258.75),
        ("南风", 258.75, 281.25),
        ("西南风", 281.25, 303.75),
        ("西风", 303.75, 326.25),
        ("西北风", 326.25, 348.75)
    ]
    for (desc, start, end) in directions:
        if start <= direction < end:
            return desc
    return "北风"

def get_upwind_direction(direction: float) -> str:
    """计算上风方向（与风向相反）"""
    upwind = (direction + 180) % 360
    return get_wind_direction_description(upwind)

def _extract_json(text: str) -> dict:
    """从AI回复中提取JSON"""
    text = text.strip()
    if "```" in text:
        start = text.find("{")
        end = text.rfind("}") + 1
        text = text[start:end]
    if text.startswith("{"):
        return json.loads(text)
    start = text.find("{")
    end = text.rfind("}") + 1
    if start >= 0 and end > start:
        return json.loads(text[start:end])
    raise ValueError("无法解析JSON")

def _fallback(req: AIAnalysisRequest, chem: dict) -> AIAnalysisResponse:
    """本地规则兜底"""
    is_toxic = "toxicity_a" in chem
    is_flammable = chem.get("combustion_heat", 0) > 0
    mass = req.leak_mass
    weather_factor = 1.0
    if req.weather in ("rainy", "foggy", "snow"):
        weather_factor *= 0.92
    if req.terrain_type in ("valley", "coastal"):
        weather_factor *= 1.12
    elif req.terrain_type in ("forest", "mountain"):
        weather_factor *= 0.9
    if req.surface_roughness > 1.0:
        weather_factor *= 0.94
    if req.wind_speed >= 8:
        weather_factor *= 1.08

    severity_mass = mass * weather_factor

    if severity_mass > 5000 or req.accident_type in ("vce", "bleve", "atomic_bomb", "hydrogen_bomb"):
        level, conf = "极高", 0.75
    elif severity_mass > 1000:
        level, conf = "高", 0.70
    elif severity_mass > 100:
        level, conf = "中", 0.65
    else:
        level, conf = "低", 0.60

    measures = ["立即启动应急预案", "切断泄漏源"]
    if is_flammable:
        measures += ["消除Maintainer围点火源", "部署消防力量"]
    if is_toxic:
        measures += ["启动有毒气体监测", f"{get_wind_direction_description(req.wind_direction)}人员佩戴防护面具"]
    if req.weather in ("rainy", "foggy", "snow"):
        measures += ["考虑低能见度条件下的交通管制与照明保障"]
    if req.terrain_type in ("valley", "coastal"):
        measures += ["重点关注低洼/沿海方向的扩散富集区域"]
    measures.append("设立警戒线并疏散无关人员")

    return AIAnalysisResponse(
        risk_level=level,
        summary=f"{chem['name_cn']}泄漏{mass}kg，{'伴有燃烧爆炸风险' if is_flammable else '存在中毒风险'}，"
                f"风速{req.wind_speed}m/s，风向{req.wind_direction}度，天气{req.weather}，地形{req.terrain_type}，需立即响应。",
        emergency_measures=measures,
        evacuation_advice=f"建议{get_wind_direction_description(req.wind_direction)}{300 if level in ('高','极高') else 150}米内人员立即撤离至{get_upwind_direction(req.wind_direction)}集合点，并避开{req.terrain_type}低洼聚集区",
        resource_needs=["消防车2-4辆", "救护车1-2辆", "环境监测车1辆", "防化服若干套"],
        prevention=["定期设备检测与维护", "完善气体泄漏报警联锁系统", "加强员工应急演练", "制定专项应急预案"],
        estimated_duration="30-90分钟",
        confidence=conf,
    )

class AIService:
    async def analyze_accident(self, req: AIAnalysisRequest) -> AIAnalysisResponse:
        """调用 DeepSeek 进行智能分析"""
        chem = get_chemical(req.chemical)
        user_msg = (
            f"事故类型: {req.accident_type}\n"
            f"化学品: {chem['name_cn']}(分子量{chem['molecular_weight']})\n"
            f"泄漏量: {req.leak_mass} kg\n"
            f"风速: {req.wind_speed} m/s\n"
            f"风向: {req.wind_direction}°\n"
            f"天气: {req.weather}\n"
            f"相对湿度: {req.humidity}%\n"
            f"降水强度: {req.precipitation} mm/h\n"
            f"地形地貌: {req.terrain_type}\n"
            f"地形坡度: {req.terrain_slope}°\n"
            f"地表粗糙度: {req.surface_roughness} m\n"
            f"补充描述: {req.description or '无'}"
        )

        try:
            async with httpx.AsyncClient(timeout=60) as client:
                resp = await client.post(
                    f"{DEEPSEEK_BASE_URL}/chat/completions",
                    headers={"Authorization": f"Bearer {DEEPSEEK_API_KEY}", "Content-Type": "application/json"},
                    json={
                        "model": DEEPSEEK_MODEL,
                        "messages": [
                            {"role": "system", "content": SYSTEM_PROMPT},
                            {"role": "user", "content": user_msg},
                        ],
                        "temperature": 0.3,
                        "max_tokens": 1500,
                    },
                )
            if resp.status_code == 200:
                content = resp.json()["choices"][0]["message"]["content"]
                data = _extract_json(content)
                return AIAnalysisResponse(**data)
            else:
                log.warning("DeepSeek API %s: %s", resp.status_code, resp.text[:200])
                raise Exception(f"API {resp.status_code}")
        except Exception as e:
            log.warning("AI 分析回退本地规则: %s", e)
            return _fallback(req, chem)
