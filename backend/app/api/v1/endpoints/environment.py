
"""环境数据API端点"""
from fastapi import APIRouter, Query, HTTPException
from typing import Optional, Dict, Any
from app.api.v1.endpoints.weather_api import WeatherAPI
from app.api.v1.endpoints.terrain_api import TerrainAPI
import logging

router = APIRouter()
log = logging.getLogger(__name__)

# 初始化API实例
weather_api = WeatherAPI(provider="openweathermap")
terrain_api = TerrainAPI(provider="amap")

@router.get("/weather")
async def get_weather(
    lat: float = Query(..., description="纬度"),
    lon: float = Query(..., description="经度"),
    provider: str = Query("openweathermap", description="天气数据提供者: openweathermap/heweather")
) -> Dict[str, Any]:
    """
    获取当前天气数据
    
    支持的天气数据提供者:
    - openweathermap: OpenWeatherMap API (推荐)
    - heweather: 和风天气API
    
    返回的天气数据:
    - temperature: 温度(°C)
    - humidity: 相对湿度(%)
    - wind_speed: 风速(m/s)
    - wind_direction: 风向(度)
    - pressure: 气压(hPa)
    - cloud_cover: 云量(%)
    - precipitation: 降水强度(mm/h)
    - weather_condition: 天气状况(sunny/cloudy/rainy/windy/foggy/snow)
    - visibility: 能见度(m)
    - provider: 使用的数据提供者
    """
    try:
        if provider not in ["openweathermap", "heweather"]:
            raise HTTPException(status_code=400, detail="不支持的天气数据提供者")
        
        api = WeatherAPI(provider=provider)
        weather_data = await api.get_current_weather(lat, lon)
        
        if weather_data:
            return weather_data
        else:
            raise HTTPException(status_code=500, detail="获取天气数据失败")
            
    except Exception as e:
        log.error(f"Error getting weather data: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取天气数据失败: {str(e)}")

@router.get("/terrain")
async def get_terrain(
    lat: float = Query(..., description="纬度"),
    lon: float = Query(..., description="经度"),
    provider: str = Query("amap", description="地形数据提供者: amap/google/tianditu")
) -> Dict[str, Any]:
    """
    获取地形地貌数据
    
    支持的地形数据提供者:
    - amap: 高德地图API (推荐)
    - google: Google Maps API
    - tianditu: 天地图API
    
    返回的地形数据:
    - terrain_type: 地形地貌类型(urban/suburban/mountain/coastal/valley/plain/forest/industrial)
    - elevation: 海拔(m)
    - slope: 地形坡度(°)
    - aspect: 坡向(°)
    - surface_roughness: 地表粗糙度(m)
    - land_cover: 土地覆盖类型
    - vegetation: 植被覆盖度(%)
    - soil_type: 土壤类型
    - distance_to_water: 距离水源(m)
    - population_density: 人口密度(人/km²)
    - building_density: 建筑密度(%)
    - provider: 使用的数据提供者
    """
    try:
        if provider not in ["amap", "google", "tianditu"]:
            raise HTTPException(status_code=400, detail="不支持的地形数据提供者")
        
        api = TerrainAPI(provider=provider)
        terrain_data = await api.get_terrain_info(lat, lon)
        
        if terrain_data:
            return terrain_data
        else:
            raise HTTPException(status_code=500, detail="获取地形数据失败")
            
    except Exception as e:
        log.error(f"Error getting terrain data: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取地形数据失败: {str(e)}")

@router.get("/combined")
async def get_combined_environment(
    lat: float = Query(..., description="纬度"),
    lon: float = Query(..., description="经度"),
    weather_provider: str = Query("openweathermap", description="天气数据提供者"),
    terrain_provider: str = Query("amap", description="地形数据提供者")
) -> Dict[str, Any]:
    """
    获取完整的环境数据(天气+地形)
    
    该接口同时获取天气和地形数据，提供完整的环境信息
    """
    try:
        # 获取天气数据
        weather_data = await get_weather(lat, lon, weather_provider)
        
        # 获取地形数据
        terrain_data = await get_terrain(lat, lon, terrain_provider)
        
        # 合并数据
        combined_data = {
            "weather": weather_data,
            "terrain": terrain_data,
            "location": {
                "lat": lat,
                "lon": lon
            }
        }
        
        return combined_data
        
    except Exception as e:
        log.error(f"Error getting combined environment data: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取环境数据失败: {str(e)}")

@router.get("/api-keys-status")
async def get_api_keys_status() -> Dict[str, Any]:
    """
    检查API密钥配置状态
    
    返回各API服务的密钥配置状态，帮助用户诊断问题
    """
    from app.api.v1.endpoints.weather_api import WEATHER_API_CONFIG
    from app.api.v1.endpoints.terrain_api import TERRAIN_API_CONFIG
    
    status = {
        "weather": {
            "openweathermap": "configured" if WEATHER_API_CONFIG["openweathermap"]["api_key"] else "not_configured",
            "heweather": "configured" if WEATHER_API_CONFIG["heweather"]["api_key"] else "not_configured"
        },
        "terrain": {
            "amap": "configured" if TERRAIN_API_CONFIG["amap"]["api_key"] else "not_configured",
            "google": "configured" if TERRAIN_API_CONFIG["google"]["api_key"] else "not_configured",
            "tianditu": "configured" if TERRAIN_API_CONFIG["tianditu"]["api_key"] else "not_configured"
        }
    }
    
    # 检查是否有任何API已配置
    has_configured = False
    for provider in status["weather"]:
        if status["weather"][provider] == "configured":
            has_configured = True
            break
    for provider in status["terrain"]:
        if status["terrain"][provider] == "configured":
            has_configured = True
            break
            
    status["has_configured"] = has_configured
    
    return status

@router.post("/api-keys")
async def update_api_keys(config: Dict[str, Any]) -> Dict[str, Any]:
    """
    更新API密钥配置
    
    接受的配置格式:
    {
        "weather": {
            "openweathermap": "YOUR_API_KEY",
            "heweather": "YOUR_API_KEY"
        },
        "terrain": {
            "amap": "YOUR_API_KEY",
            "google": "YOUR_API_KEY",
            "tianditu": "YOUR_API_KEY"
        }
    }
    """
    try:
        from app.api.v1.endpoints.weather_api import WEATHER_API_CONFIG
        from app.api.v1.endpoints.terrain_api import TERRAIN_API_CONFIG
        
        # 更新天气API密钥
        if "weather" in config:
            for provider in config["weather"]:
                if provider in WEATHER_API_CONFIG and isinstance(config["weather"][provider], str):
                    WEATHER_API_CONFIG[provider]["api_key"] = config["weather"][provider]
                    log.info(f"Updated {provider} weather API key")
        
        # 更新地形API密钥
        if "terrain" in config:
            for provider in config["terrain"]:
                if provider in TERRAIN_API_CONFIG and isinstance(config["terrain"][provider], str):
                    TERRAIN_API_CONFIG[provider]["api_key"] = config["terrain"][provider]
                    log.info(f"Updated {provider} terrain API key")
        
        return {"message": "API密钥配置更新成功", "status": await get_api_keys_status()}
        
    except Exception as e:
        log.error(f"Error updating API keys: {str(e)}")
        raise HTTPException(status_code=500, detail=f"更新API密钥失败: {str(e)}")
