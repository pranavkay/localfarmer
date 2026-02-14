import requests

class WeatherService:
    @staticmethod
    def get_weather_report(lat: float, lon: float) -> dict:
        """
        Fetches current weather + 7 day forecast from OpenMeteo.
        """
        try:
            url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,rain,weather_code&daily=temperature_2m_max,temperature_2m_min,precipitation_sum&timezone=auto"
            response = requests.get(url)
            data = response.json()
            
            report = {"current": "", "forecast": ""}
            
            # Current
            if 'current' in data:
                temp = data['current']['temperature_2m']
                rain = data['current']['rain']
                condition = "Sunny ☀️"
                if rain > 0: condition = "Rainy 🌧️"
                elif temp > 30: condition = "Hot 🥵"
                elif temp < 15: condition = "Cold ❄️"
                report["current"] = f"Now: {condition}, {temp}°C"
                
            # Forecast (Next 3 days)
            if 'daily' in data:
                daily = data['daily']
                forecast_lines = []
                for i in range(1, 4): # Get next 3 days
                    t_max = daily['temperature_2m_max'][i]
                    p_sum = daily['precipitation_sum'][i]
                    day_cond = "Cloudy" if p_sum > 0 else "Clear"
                    forecast_lines.append(f"Day {i}: {day_cond}, Max {t_max}°C")
                report["forecast"] = "\n".join(forecast_lines)
                
            return report
        except Exception as e:
            print(f"Weather Error: {e}")
            return {"current": "Unavailable", "forecast": "Unavailable"}
