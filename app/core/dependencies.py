"""全局依赖注入 (Dependency Injection)"""
from app.services.ai_service import AIService
from app.services.simulation_service import SimulationService

# 全局单例服务
_ai_service_instance = AIService()
_simulation_service_instance = SimulationService()

def get_ai_service() -> AIService:
    return _ai_service_instance

def get_simulation_service() -> SimulationService:
    return _simulation_service_instance
