"""模拟推演 API (Thin Controller)"""
from fastapi import APIRouter, HTTPException, Depends
from app.models import SimulationRequest
from app.core.dependencies import get_simulation_service
from app.services.simulation_service import SimulationService
from app.engine.consequence import consequence_severity

router = APIRouter(prefix="/api/sim", tags=["simulation"])

@router.post("/run")
async def run_simulation(req: SimulationRequest, service: SimulationService = Depends(get_simulation_service)):
    """异步执行事故模拟计算，返回任务ID"""
    task_id = service.submit_simulation(req)
    return {"message": "Task submitted", "task_id": task_id, "status": "pending"}

@router.get("/status/{task_id}")
async def get_simulation_status(task_id: str, service: SimulationService = Depends(get_simulation_service)):
    """轮询推演任务状态"""
    status_data = service.get_task_status(task_id)
    if not status_data:
        raise HTTPException(status_code=404, detail="Task not found")
    return status_data

@router.get("/chemicals")
async def list_chemicals():
    """获取化学品列表"""
    from app.engine.consequence import CHEMICALS
    items = []
    for key, v in CHEMICALS.items():
        items.append({"id": key, "name_cn": v["name_cn"], "combustion_heat": v["combustion_heat"],
                       "density_liquid": v["density_liquid"], "density_gas": v["density_gas"],
                       "boiling_point": v["boiling_point"]})
    return items

@router.get("/history")
async def list_history(service: SimulationService = Depends(get_simulation_service)):
    """获取历史模拟记录"""
    return service.get_history()

@router.get("/consequence")
async def calc_consequence(death_r: float = 50, serious_r: float = 100, minor_r: float = 200, property_r: float = 300):
    """后果严重度评估"""
    return consequence_severity(death_r, serious_r, minor_r, property_r)
