"""
IP Geolocation and Reputation Service
"""
import aiohttp
import asyncio

async def get_ip_geolocation(ip: str):
    """
    Get geolocation for IP address using ip-api.com (free)
    """
    try:
        url = f"http://ip-api.com/json/{ip}"
        
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=5)) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    # IP-API returns success or fail status
                    if data.get("status") == "fail":
                        return default_geo()
                        
                    return {
                        "source_country": data.get("country", "Unknown"),
                        "source_code": data.get("countryCode", "xx").lower(),
                        "city": data.get("city", "Unknown"),
                        "source_lat": data.get("lat", 0),
                        "source_lng": data.get("lon", 0),
                        "org": data.get("org", "Unknown"),
                        "asn": data.get("isp", "Unknown")
                    }
        
        return default_geo()
    
    except Exception as e:
        print(f"Geolocation error for {ip}: {e}")
        return default_geo()

def default_geo():
    return {
        "source_country": "Unknown",
        "source_code": "un",
        "city": "Unknown",
        "source_lat": 0,
        "source_lng": 0,
        "org": "Unknown",
        "asn": "Unknown"
    }
