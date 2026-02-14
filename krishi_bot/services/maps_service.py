import aiohttp
from core.config import GOOGLE_MAPS_API_KEY

class MapsService:
    @staticmethod
    def get_satellite_image_url(lat: float, lon: float, zoom: int = 18) -> str:
        """
        Generates a Google Maps Static API URL for a satellite view of the given coordinates.
        """
        if not GOOGLE_MAPS_API_KEY:
            return "https://maps.googleapis.com/maps/api/staticmap?center=0,0&zoom=1&size=600x400&maptype=satellite" # Fallback/Mock
            
        base_url = "https://maps.googleapis.com/maps/api/staticmap"
        params = [
            f"center={lat},{lon}",
            f"zoom={zoom}",
            "size=600x400",
            "maptype=satellite",
            f"key={GOOGLE_MAPS_API_KEY}",
            f"markers=color:red%7Clabel:F%7C{lat},{lon}"
        ]
        return f"{base_url}?{'&'.join(params)}"

    @staticmethod
    async def validate_location(lat: float, lon: float) -> bool:
        # Placeholder for more complex validation if needed
        return True
