
"""地形地貌API集成模块"""
import httpx
from typing import Optional, Dict, Any
import logging

log = logging.getLogger(__name__)

# API配置
TERRAIN_API_CONFIG = {
    "amap": {
        "base_url": "https://restapi.amap.com",
        "api_key": "137b19f109fb67be398622c9929d3abb",  # 需要配置
        "timeout": 30
    },
    "google": {
        "base_url": "https://maps.googleapis.com/maps/api",
        "api_key": "",  # 需要配置
        "timeout": 30
    },
    "tianditu": {
        "base_url": "https://api.tianditu.gov.cn",
        "api_key": "",  # 需要配置
        "timeout": 30
    }
}

class TerrainAPI:
    """地形地貌数据获取接口"""
    
    def __init__(self, provider: str = "amap"):
        self.provider = provider
        self.config = TERRAIN_API_CONFIG.get(provider, TERRAIN_API_CONFIG["amap"])
    
    async def get_terrain_info(self, lat: float, lon: float) -> Optional[Dict[str, Any]]:
        """
        获取地形地貌数据
        
        参数:
            lat: 纬度
            lon: 经度
            
        返回:
            包含以下字段的字典:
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
        """
        try:
            if self.provider == "amap":
                return await self._get_amap(lat, lon)
            elif self.provider == "google":
                return await self._get_google(lat, lon)
            elif self.provider == "tianditu":
                return await self._get_tianditu(lat, lon)
            else:
                log.warning(f"Unknown terrain provider: {self.provider}")
                return None
        except Exception as e:
            log.error(f"Failed to get terrain data: {e}")
            return None
    
    async def _get_amap(self, lat: float, lon: float) -> Dict[str, Any]:
        """高德地图API"""
        config = TERRAIN_API_CONFIG["amap"]
        if not config["api_key"] or config["api_key"] == "":
            log.warning("Amap API key not configured")
            return self._get_default_terrain()
        
        try:
            location = f"{lon},{lat}"
            
            url = f"{self.config['base_url']}/v3/geocode/regeo"
            params = {
                "key": self.config["api_key"],
                "location": location,
                "radius": 1000,
                "extensions": "all"
            }
            
            async with httpx.AsyncClient(timeout=self.config["timeout"]) as client:
                response = await client.get(url, params=params)
            
            if response.status_code != 200:
                log.error(f"Amap API error: {response.status_code} - {response.text}")
                return self._get_default_terrain()
            
            data = response.json()
            
            if data.get("status") != "1":
                log.error(f"Amap API error: {data.get('info', 'Unknown error')}")
                return self._get_default_terrain()
            
            regeocode = data.get("regeocode", {})
            
            return self._parse_amap_data(regeocode)
            
        except Exception as e:
            log.error(f"Amap API request failed: {e}")
            return self._get_default_terrain()
    
    def _parse_amap_data(self, regeocode: Dict) -> Dict[str, Any]:
        """解析高德地图返回的数据"""
        address = regeocode.get("formatted_address", "")
        address_components = regeocode.get("addressComponent", {})
        
        terrain_type = self._determine_terrain_type(address, address_components)
        
        return {
            "terrain_type": terrain_type,
            "address": address,
            "elevation": self._extract_elevation(regeocode),
            "slope": self._estimate_slope(terrain_type),
            "aspect": 0,
            "surface_roughness": self._get_roughness(terrain_type),
            "land_cover": self._get_land_cover(terrain_type),
            "vegetation": self._get_vegetation(terrain_type),
            "soil_type": self._get_soil_type(terrain_type),
            "distance_to_water": self._get_water_distance(regeocode),
            "population_density": self._estimate_population_density(terrain_type),
            "building_density": self._estimate_building_density(terrain_type),
            "provider": "amap"
        }
    
    async def _get_google(self, lat: float, lon: float) -> Dict[str, Any]:
        """Google Maps API"""
        config = TERRAIN_API_CONFIG["google"]
        if not config["api_key"] or config["api_key"] == "":
            log.warning("Google Maps API key not configured")
            return self._get_default_terrain()
        
        try:
            url = f"{config['base_url']}/elevation/json"
            params = {
                "key": config["api_key"],
                "locations": f"{lat},{lon}"
            }
            
            async with httpx.AsyncClient(timeout=config["timeout"]) as client:
                response = await client.get(url, params=params)
            
            if response.status_code != 200:
                log.error(f"Google Maps API error: {response.status_code} - {response.text}")
                return self._get_default_terrain()
            
            data = response.json()
            
            elevation = data["results"][0]["elevation"]
            
            return {
                "terrain_type": "urban",
                "elevation": elevation,
                "slope": 0,
                "aspect": 0,
                "surface_roughness": 0.8,
                "land_cover": "urban",
                "vegetation": 0,
                "soil_type": "concrete",
                "distance_to_water": 1000,
                "population_density": 10000,
                "building_density": 30,
                "provider": "google"
            }
            
        except Exception as e:
            log.error(f"Google Maps API request failed: {e}")
            return self._get_default_terrain()
    
    async def _get_tianditu(self, lat: float, lon: float) -> Dict[str, Any]:
        """天地图API"""
        config = TERRAIN_API_CONFIG["tianditu"]
        if not config["api_key"] or config["api_key"] == "":
            log.warning("Tianditu API key not configured")
            return self._get_default_terrain()
        
        return self._get_default_terrain()
    
    def _determine_terrain_type(self, address: str, components: Dict) -> str:
        """根据地址信息判断地形类型"""
        address = address.lower()
        
        if "山地" in address or "山区" in address:
            return "mountain"
        elif "沿海" in address or "海滨" in address:
            return "coastal"
        elif "平原" in address:
            return "plain"
        elif "河谷" in address or "山谷" in address:
            return "valley"
        elif "森林" in address or "树林" in address:
            return "forest"
        elif "工业区" in address or "工业园" in address:
            return "industrial"
        elif "郊区" in address or "郊外" in address:
            return "suburban"
        else:
            return "urban"
    
    def _extract_elevation(self, regeocode: Dict) -> float:
        """提取海拔信息"""
        return 0.0
    
    def _estimate_slope(self, terrain_type: str) -> float:
        """根据地形类型估算坡度"""
        slope_map = {
            "urban": 0.5,
            "suburban": 1.0,
            "mountain": 15.0,
            "coastal": 1.5,
            "valley": 8.0,
            "plain": 0.3,
            "forest": 5.0,
            "industrial": 0.5
        }
        return slope_map.get(terrain_type, 2.0)
    
    def _get_roughness(self, terrain_type: str) -> float:
        """根据地形类型获取地表粗糙度"""
        roughness_map = {
            "urban": 0.8,
            "suburban": 0.6,
            "mountain": 1.2,
            "coastal": 0.5,
            "valley": 0.9,
            "plain": 0.3,
            "forest": 1.5,
            "industrial": 0.7
        }
        return roughness_map.get(terrain_type, 0.8)
    
    def _get_land_cover(self, terrain_type: str) -> str:
        """根据地形类型获取土地覆盖类型"""
        cover_map = {
            "urban": "urban",
            "suburban": "grassland",
            "mountain": "forest",
            "coastal": "water",
            "valley": "forest",
            "plain": "agriculture",
            "forest": "forest",
            "industrial": "urban"
        }
        return cover_map.get(terrain_type, "urban")
    
    def _get_vegetation(self, terrain_type: str) -> float:
        """根据地形类型获取植被覆盖度"""
        vegetation_map = {
            "urban": 5,
            "suburban": 30,
            "mountain": 80,
            "coastal": 10,
            "valley": 60,
            "plain": 40,
            "forest": 95,
            "industrial": 10
        }
        return vegetation_map.get(terrain_type, 20)
    
    def _get_soil_type(self, terrain_type: str) -> str:
        """根据地形类型获取土壤类型"""
        soil_map = {
            "urban": "concrete",
            "suburban": "loam",
            "mountain": "rocky",
            "coastal": "sandy",
            "valley": "clay",
            "plain": "loam",
            "forest": "organic",
            "industrial": "concrete"
        }
        return soil_map.get(terrain_type, "concrete")
    
    def _get_water_distance(self, regeocode: Dict) -> float:
        """估算到水源的距离"""
        return 1000.0
    
    def _estimate_population_density(self, terrain_type: str) -> float:
        """根据地形类型估算人口密度"""
        density_map = {
            "urban": 10000,
            "suburban": 2000,
            "mountain": 100,
            "coastal": 5000,
            "valley": 500,
            "plain": 800,
            "forest": 50,
            "industrial": 3000
        }
        return density_map.get(terrain_type, 1000)
    
    def _estimate_building_density(self, terrain_type: str) -> float:
        """根据地形类型估算建筑密度"""
        building_map = {
            "urban": 40,
            "suburban": 15,
            "mountain": 5,
            "coastal": 20,
            "valley": 10,
            "plain": 8,
            "forest": 2,
            "industrial": 30
        }
        return building_map.get(terrain_type, 20)
    
    def _get_default_terrain(self) -> Dict[str, Any]:
        """返回默认地形数据"""
        return {
            "terrain_type": "urban",
            "elevation": 0,
            "slope": 2.0,
            "aspect": 0,
            "surface_roughness": 0.8,
            "land_cover": "urban",
            "vegetation": 20,
            "soil_type": "concrete",
            "distance_to_water": 1000,
            "population_density": 10000,
            "building_density": 30,
            "provider": "default"
        }
