import httpx
from pydantic import BaseModel, Field
from app.tools.base_tool import BaseTool
from app.tools.decorators import register_tool
from app.tools.utils.pinyin_utils import normalize_city


class WeatherArgs(BaseModel):
    city: str = Field(..., min_length=1, description="city name")


@register_tool("weather")
class WeatherTool(BaseTool):
    GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
    WEATHER_URL = "https://api.open-meteo.com/v1/forecast"

    WEATHER_CODES = {
        0: "晴朗",
        1: "大致晴朗",
        2: "局部多云",
        3: "阴天",
        45: "有雾",
        48: "雾凇",
        51: "小毛毛雨",
        53: "中等毛毛雨",
        55: "强毛毛雨",
        61: "小雨",
        63: "中雨",
        65: "大雨",
        71: "小雪",
        73: "中雪",
        75: "大雪",
        80: "小阵雨",
        81: "中等阵雨",
        82: "强阵雨",
        95: "雷暴",
        96: "雷暴伴有小冰雹",
        99: "雷暴伴有大冰雹"
    }

    @property
    def name(self) -> str:
        return "weather"

    @property
    def description(self) -> str:
        return "Weather tool"

    @property
    def args_schema(self) -> type[BaseModel]:
        return WeatherArgs

    async def execute(self, **kwargs) -> dict:
        city = normalize_city(kwargs.pop("city"))
        async with httpx.AsyncClient(timeout=5) as client:
            geo_response = await client.get(self.GEOCODING_URL, params={
                "name": city,
                "count": 1,
                "language": "ch",
                "format": "json"
            })
            geo_response.raise_for_status()
            geo_data = geo_response.json()
            locations = geo_data.get("results", [])
            if not locations:
                return {
                    "result": "failed : 未找到该城市",
                    "city": city
                }
            location = locations[0]
            latitude = location["latitude"]
            longitude = location["longitude"]

            weather_response = await client.get(self.WEATHER_URL, params={
                "latitude": latitude,
                "longitude": longitude,
                "current": (
                    "temperature_2m,"
                    "relative_humidity_2m,"
                    "apparent_temperature,"
                    "is_day,"
                    "precipitation,"
                    "weather_code,"
                    "wind_speed_10m"
                ),
                "timezone": "auto"
            })
            weather_response.raise_for_status()
            weather_data = weather_response.json()
            current = weather_data["current"]
            weather_code = current["weather_code"]
            return {
                "result": "success",
                "city": location["name"],
                "country": location.get("country"),
                "timezone": weather_data.get("timezone"),
                "time": current["time"],
                "temperature": current["temperature_2m"],
                "feels_like": current["apparent_temperature"],
                "humidity": current["relative_humidity_2m"],
                "wind_speed": current["wind_speed_10m"],
                "precipitation": current["precipitation"],
                "is_day": bool(current["is_day"]),
                "weather_code": weather_code,
                "weather": self.WEATHER_CODES.get(
                    weather_code,
                    "未知天气"
                )
            }
