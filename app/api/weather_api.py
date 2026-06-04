
"""天气API集成模块"""
import httpx
from typing import Optional, Dict, Any
import logging

log = logging.getLogger(__name__)

# API配置
WEATHER_API_CONFIG = {
    "openweathermap": {
        "base_url": "https://api.openweathermap.org/data/2.5",
        "api_key": "83261c0976939204090c053d25be062c",  # 需要配置
        "timeout": 30
    },
    "heweather": {
        "base_url": "https://api.qweather.com/v7",
        "api_key": "f9cea6784c874e7980fbfa3ea2ba8afd",  # 需要配置
        "timeout": 30
    }
}

class WeatherAPI:
    """天气数据获取接口"""
    
    def __init__(self, provider: str = "openweathermap"):
        self.provider = provider
        self.config = WEATHER_API_CONFIG.get(provider, WEATHER_API_CONFIG["openweathermap"])
    
    async def get_current_weather(self, lat: float, lon: float) -> Optional[Dict[str, Any]]:
        """
        获取当前天气数据
        
        参数:
            lat: 纬度
            lon: 经度
            
        返回:
            包含以下字段的字典:
            - temperature: 温度(°C)
            - humidity: 相对湿度(%)
            - wind_speed: 风速(m/s)
            - wind_direction: 风向(度)
            - pressure: 气压(hPa)
            - cloud_cover: 云量(%)
            - precipitation: 降水强度(mm/h)
            - weather_condition: 天气状况(sunny/cloudy/rainy/windy/foggy/snow)
            - visibility: 能见度(m)
        """
        try:
            if self.provider == "openweathermap":
                return await self._get_openweathermap(lat, lon)
            elif self.provider == "heweather":
                return await self._get_heweather(lat, lon)
            else:
                log.warning(f"Unknown weather provider: {self.provider}")
                return None
        except Exception as e:
            log.error(f"Failed to get weather data: {e}")
            return None
    
    async def _get_openweathermap(self, lat: float, lon: float) -> Dict[str, Any]:
        """OpenWeatherMap API"""
        config = WEATHER_API_CONFIG["openweathermap"]
        if not config["api_key"] or config["api_key"] == "":
            log.warning("OpenWeatherMap API key not configured")
            return self._get_default_weather()
        
        url = f"{self.config['base_url']}/weather"
        params = {
            "lat": lat,
            "lon": lon,
            "appid": self.config["api_key"],
            "units": "metric",
            "lang": "zh_cn"
        }
        
        async with httpx.AsyncClient(timeout=self.config["timeout"]) as client:
            response = await client.get(url, params=params)
        
        if response.status_code != 200:
            log.error(f"OpenWeatherMap API error: {response.status_code} - {response.text}")
            return self._get_default_weather()
        
        data = response.json()
        
        return {
            "temperature": data["main"]["temp"],
            "humidity": data["main"]["humidity"],
            "wind_speed": data["wind"]["speed"],
            "wind_direction": data["wind"]["deg"],
            "pressure": data["main"]["pressure"],
            "cloud_cover": data["clouds"]["all"],
            "precipitation": data.get("rain", {}).get("1h", 0),
            "weather_condition": self._map_weather_code(data["weather"][0]["id"]),
            "visibility": data.get("visibility", 10000),
            "provider": "openweathermap"
        }
    
    async def _get_heweather(self, lat: float, lon: float) -> Dict[str, Any]:
        """和风天气API"""
        config = WEATHER_API_CONFIG["heweather"]
        if not config["api_key"] or config["api_key"] == "":
            log.warning("和风天气API key not configured")
            return self._get_default_weather()
        
        url = f"{config['base_url']}/weather/now"
        params = {
            "location": f"{lon},{lat}",
            "key": config["api_key"]
        }
        
        async with httpx.AsyncClient(timeout=config["timeout"]) as client:
            response = await client.get(url, params=params)
        
        if response.status_code != 200:
            log.error(f"和风天气API error: {response.status_code} - {response.text}")
            return self._get_default_weather()
        
        data = response.json()
        
        if data["code"] != "200":
            log.error(f"和风天气API error: {data['code']} - {data.get('msg', 'Unknown error')}")
            return self._get_default_weather()
        
        now = data["now"]
        
        return {
            "temperature": float(now["temp"]),
            "humidity": float(now["humidity"]),
            "wind_speed": float(now["windSpeed"]),
            "wind_direction": self._parse_wind_direction(now["windDir"]),
            "pressure": float(now["pressure"]),
            "cloud_cover": float(now["cloud"]),
            "precipitation": float(now.get("precip", 0)),
            "weather_condition": self._map_weather_text(now["text"]),
            "visibility": float(now["vis"]),
            "provider": "heweather"
        }
    
    def _map_weather_code(self, code: int) -> str:
        """将OpenWeatherMap天气代码映射到系统天气类型"""
        if code < 300:
            return "rainy"
        elif code < 600:
            return "rainy"
        elif code < 700:
            return "snow"
        elif code == 800:
            return "sunny"
        elif code < 805:
            return "cloudy"
        else:
            return "cloudy"
    
    def _parse_wind_direction(self, wind_dir: str) -> float:
        """解析中文风向描述为角度"""
        direction_map = {
            "北": 0,
            "东北": 45,
            "东": 90,
            "东南": 135,
            "南": 180,
            "西南": 225,
            "西": 270,
            "西北": 315
        }
        
        for dir_text, angle in direction_map.items():
            if dir_text in wind_dir:
                return angle
        return 0
    
    def _map_weather_text(self, text: str) -> str:
        """和风天气文本到系统天气类型的映射"""
        text = text.lower()
        if "晴" in text:
            return "sunny"
        elif "云" in text:
            return "cloudy"
        elif "雨" in text:
            return "rainy"
        elif "雪" in text:
            return "snow"
        elif "雾" in text:
            return "foggy"
        elif "风" in text:
            return "windy"
        else:
            return "cloudy"
    
    def _get_default_weather(self) -> Dict[str, Any]:
        """返回默认天气数据"""
        return {
            "temperature": 25,
            "humidity": 60,
            "wind_speed": 3.0,
            "wind_direction": 0,
            "pressure": 1013,
            "cloud_cover": 20,
            "precipitation": 0,
            "weather_condition": "sunny",
            "visibility": 10000,
            "provider": "default"
        }
