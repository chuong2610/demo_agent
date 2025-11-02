from typing import Annotated
import requests
import logging
from semantic_kernel.functions import kernel_function

logger = logging.getLogger(__name__)


class WeatherPlugin:
    """
    Plugin để lấy thông tin thời tiết
    Sử dụng OpenWeatherMap API (hoặc API tương tự)
    """
    
    def __init__(self, api_key: str = None):
        """
        Khởi tạo Weather Plugin
        
        Args:
            api_key: API key cho weather service (OpenWeatherMap)
        """
        self.api_key = api_key
        self.base_url = "https://api.openweathermap.org/data/2.5/weather"
    
    @kernel_function(
        name="get_current_weather",
        description="Lấy thông tin thời tiết hiện tại của một địa điểm"
    )
    def get_current_weather(
        self,
        location: Annotated[str, "Tên thành phố hoặc địa điểm cần lấy thời tiết"]
    ) -> Annotated[str, "Thông tin thời tiết"]:
        """
        Lấy thông tin thời tiết hiện tại
        
        Args:
            location: Tên địa điểm (vd: "Hanoi", "Ho Chi Minh City")
        
        Returns:
            String chứa thông tin thời tiết
        """
        try:
            if not self.api_key:
                return self._get_mock_weather(location)
            
            # Gọi API thực tế
            params = {
                "q": location,
                "appid": self.api_key,
                "units": "metric",  # Sử dụng độ C
                "lang": "vi"  # Tiếng Việt
            }
            
            response = requests.get(self.base_url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                
                temp = data["main"]["temp"]
                feels_like = data["main"]["feels_like"]
                humidity = data["main"]["humidity"]
                description = data["weather"][0]["description"]
                wind_speed = data["wind"]["speed"]
                
                weather_info = (
                    f"Thời tiết tại {location}:\n"
                    f"- Nhiệt độ: {temp}°C (cảm giác như {feels_like}°C)\n"
                    f"- Mô tả: {description}\n"
                    f"- Độ ẩm: {humidity}%\n"
                    f"- Tốc độ gió: {wind_speed} m/s"
                )
                
                return weather_info
            else:
                logger.error(f"Weather API error: {response.status_code}")
                return f"Không thể lấy thông tin thời tiết cho {location}"
                
        except requests.exceptions.Timeout:
            logger.error("Weather API timeout")
            return "Timeout khi lấy thông tin thời tiết"
        except Exception as e:
            logger.error(f"Error getting weather: {e}")
            return f"Lỗi khi lấy thông tin thời tiết: {str(e)}"
    
    def _get_mock_weather(self, location: str) -> str:
        """
        Trả về dữ liệu thời tiết giả lập (dùng khi không có API key)
        
        Args:
            location: Tên địa điểm
        
        Returns:
            Mock weather data
        """
        return (
            f"Thời tiết tại {location} (dữ liệu mô phỏng):\n"
            f"- Nhiệt độ: 28°C (cảm giác như 30°C)\n"
            f"- Mô tả: Trời nắng, có mây\n"
            f"- Độ ẩm: 65%\n"
            f"- Tốc độ gió: 3.5 m/s\n"
            f"(Lưu ý: Đây là dữ liệu giả lập. Vui lòng cung cấp API key để lấy dữ liệu thực)"
        )
    
    @kernel_function(
        name="get_weather_forecast",
        description="Lấy dự báo thời tiết 5 ngày tới"
    )
    def get_weather_forecast(
        self,
        location: Annotated[str, "Tên thành phố hoặc địa điểm"]
    ) -> Annotated[str, "Dự báo thời tiết"]:
        """
        Lấy dự báo thời tiết (mở rộng trong tương lai)
        
        Args:
            location: Tên địa điểm
        
        Returns:
            Forecast information
        """
        return (
            f"Dự báo thời tiết 5 ngày tới cho {location}:\n"
            f"- Ngày 1: 28-32°C, nắng\n"
            f"- Ngày 2: 27-31°C, có mây\n"
            f"- Ngày 3: 26-30°C, mưa rải rác\n"
            f"- Ngày 4: 25-29°C, nhiều mây\n"
            f"- Ngày 5: 27-31°C, nắng\n"
            f"(Dữ liệu mô phỏng)"
        )
