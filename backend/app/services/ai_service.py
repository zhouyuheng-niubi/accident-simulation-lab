import asyncio
import json
import logging
from typing import Dict, Any, List
from datetime import datetime
import httpx
from app.core.config import settings

logger = logging.getLogger(__name__)

class AIService:
    """AI智能分析服务"""
    
    def __init__(self):
        self.api_key=<REDACTED_CREDENTIAL>settings.DEEPSEEK_API_KEY
        self.model = settings.DEEPSEEK_MODEL
        self.base_url = settings.DEEPSEEK_BASE_URL
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            headers={"Authorization": f"Bearer {self.api_key}"}
        )
        
        # 知识库
        self.knowledge_base = {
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
            },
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
    
    async def analyze_scenario(self, scenario_data: Dict[str, Any]) -> Dict[str, Any]:
        """分析事故场景"""
        try:
            # 提取场景信息
            accident_type = scenario_data.get("accident_type", "fire")
            chemical_type = scenario_data.get("chemical_type", "benzene")
            leak_amount = scenario_data.get("leak_amount", 1000)
            weather_condition = scenario_data.get("weather_condition", "sunny")
            wind_speed = scenario_data.get("wind_speed", 5)
            
            # 构建分析提示
            prompt = self._build_analysis_prompt(
                accident_type, chemical_type, leak_amount, weather_condition, wind_speed
            )
            
            # 调用DeepSeek API
            response = await self._call_deepseek_api(prompt)
            
            # 解析响应
            analysis_result = self._parse_analysis_response(response, scenario_data)
            
            # 添加本地知识库增强
            enhanced_result = self._enhance_with_knowledge(analysis_result, scenario_data)
            
            return enhanced_result
            
        except Exception as e:
            logger.error(f"AI分析失败: {e}")
            # 返回本地分析结果作为备选
            return self._fallback_analysis(scenario_data)
    
    def _build_analysis_prompt(self, accident_type: str, chemical_type: str, 
                              leak_amount: int, weather_condition: str, wind_speed: float) -> str:
        """构建分析提示"""
        chemical_info = self.knowledge_base["chemicals"].get(chemical_type, {})
        accident_info = self.knowledge_base["accident_types"].get(accident_type, {})
        
        prompt = f"""
作为化工安全专家，请分析以下事故场景：

事故类型：{accident_info.get('name', accident_type)}
化学物质：{chemical_info.get('name', chemical_type)}
泄漏量：{leak_amount} kg
天气条件：{weather_condition}
风速：{wind_speed} m/s

请从以下维度进行专业分析：

1. 风险等级评估（低/中/高/极高）
2. 影响范围预测（影响半径、扩散路径）
3. 人员伤亡风险评估
4. 环境影响评估
5. 应急处置措施（优先级排序）
6. 疏散建议（范围、路线）
7. 救援资源配置建议
8. 预防措施建议

请以JSON格式返回分析结果，包含以下字段：
{{
    "risk_level": "风险等级",
    "impact_radius": "影响半径(米)",
    "casualty_risk": "伤亡风险评估",
    "environmental_impact": "环境影响评估",
    "emergency_measures": ["应急措施列表"],
    "evacuation_advice": "疏散建议",
    "resource_requirements": "救援资源需求",
    "prevention_measures": ["预防措施列表"],
    "estimated_duration": "预计处理时间",
    "confidence_level": "分析置信度(0-1)"
}}

请基于专业知识和实际经验进行分析，确保建议的可操作性和科学性。
"""
        return prompt
    
    async def _call_deepseek_api(self, prompt: str) -> str:
        """调用DeepSeek API"""
        try:
            response = await self.client.post(
                "/chat/completions",
                json={
                    "model": self.model,
                    "messages": [
                        {
                            "role": "system",
                            "content": "你是一位专业的化工安全专家，具有丰富的事故分析和应急处置经验。"
                        },
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    "temperature": 0.3,
                    "max_tokens": 2000
                },
                timeout=30.0
            )
            
            if response.status_code == 200:
                result = response.json()
                return result["choices"][0]["message"]["content"]
            else:
                logger.error(f"DeepSeek API调用失败: {response.status_code}")
                raise Exception("API调用失败")
                
        except Exception as e:
            logger.error(f"DeepSeek API调用异常: {e}")
            raise
    
    def _parse_analysis_response(self, response: str, scenario_data: Dict) -> Dict[str, Any]:
        """解析AI响应"""
        try:
            # 尝试解析JSON响应
            if "```json" in response:
                json_start = response.find("```json") + 7
                json_end = response.find("```", json_start)
                json_str = response[json_start:json_end].strip()
            else:
                # 尝试直接解析
                json_str = response.strip()
            
            analysis_data = json.loads(json_str)
            
            # 添加元数据
            analysis_data.update({
                "analysis_timestamp": datetime.now().isoformat(),
                "scenario_data": scenario_data,
                "analysis_source": "deepseek_ai",
                "confidence_level": analysis_data.get("confidence_level", 0.8)
            })
            
            return analysis_data
            
        except Exception as e:
            logger.error(f"AI响应解析失败: {e}")
            # 返回基础解析结果
            return {
                "risk_level": "中等",
                "impact_radius": 150,
                "emergency_measures": ["启动应急预案", "疏散人员", "联系救援"],
                "analysis_timestamp": datetime.now().isoformat(),
                "analysis_source": "deepseek_ai",
                "confidence_level": 0.6,
                "raw_response": response
            }
    
    def _enhance_with_knowledge(self, analysis_result: Dict, scenario_data: Dict) -> Dict[str, Any]:
        """使用知识库增强分析结果"""
        accident_type = scenario_data.get("accident_type", "fire")
        chemical_type = scenario_data.get("chemical_type", "benzene")
        
        # 获取知识库信息
        chemical_info = self.knowledge_base["chemicals"].get(chemical_type, {})
        accident_info = self.knowledge_base["accident_types"].get(accident_type, {})
        
        # 增强分析结果
        enhanced = analysis_result.copy()
        
        # 添加化学物质详细信息
        enhanced["chemical_info"] = chemical_info
        
        # 添加事故类型详细信息
        enhanced["accident_type_info"] = accident_info
        
        # 计算修正的影响半径
        if "evacuation_radius" in accident_info:
            base_radius = accident_info["evacuation_radius"]
            wind_factor = 1 + (scenario_data.get("wind_speed", 5) / 20)
            enhanced["impact_radius"] = int(base_radius * wind_factor)
        
        # 添加具体的应急措施
        if "control_measures" in accident_info:
            enhanced["specific_measures"] = accident_info["control_measures"]
        
        return enhanced
    
    def _fallback_analysis(self, scenario_data: Dict) -> Dict[str, Any]:
        """备选分析（当AI服务不可用时）"""
        accident_type = scenario_data.get("accident_type", "fire")
        chemical_type = scenario_data.get("chemical_type", "benzene")
        leak_amount = scenario_data.get("leak_amount", 1000)
        
        # 基于规则的简单分析
        risk_rules = {
            ("fire", "benzene"): {"risk": "高", "radius": 200},
            ("explosion", "lng"): {"risk": "极高", "radius": 500},
            ("gas_leak", "chlorine"): {"risk": "极高", "radius": 400},
        }
        
        key = (accident_type, chemical_type)
        rule = risk_rules.get(key, {"risk": "中等", "radius": 150})
        
        # 根据泄漏量调整
        if leak_amount > 5000:
            rule["risk"] = "极高" if rule["risk"] != "极高" else "极高"
            rule["radius"] = int(rule["radius"] * 1.5)
        
        return {
            "risk_level": rule["risk"],
            "impact_radius": rule["radius"],
            "casualty_risk": "根据泄漏量和影响半径评估",
            "environmental_impact": "需要环境监测和评估",
            "emergency_measures": [
                "立即启动应急预案",
                "疏散影响区域人员",
                "联系专业救援队伍",
                "进行环境监测"
            ],
            "evacuation_advice": f"建议疏散半径{rule['radius']}米内所有人员",
            "resource_requirements": "消防车、救护车、环境监测设备",
            "prevention_measures": [
                "定期设备检查",
                "加强安全培训",
                "完善监测系统",
                "制定详细预案"
            ],
            "estimated_duration": "30-60分钟",
            "analysis_timestamp": datetime.now().isoformat(),
            "analysis_source": "rule_based",
            "confidence_level": 0.7
        }
    
    async def close(self):
        """关闭客户端连接"""
        await self.client.aclose()
