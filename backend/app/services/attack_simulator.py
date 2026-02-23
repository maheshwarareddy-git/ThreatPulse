import asyncio
import random
import json
from datetime import datetime
from typing import List, Dict
import structlog

logger = structlog.get_logger()

ATTACK_TYPES = [
    "SSH Brute Force",
    "SQL Injection",
    "XSS Attempt",
    "Port Scan",
    "DDoS Attempt",
    "Ransomware beacon",
    "IoT Botnet Activity",
    "Directory Traversal"
]

# Simplified Geo-coordinates for simulation (Lat, Lng, Country Code, Country Name)
HOTSPOTS = [
    (35.86, 104.19, "CN", "China"),
    (61.52, 105.31, "RU", "Russia"),
    (37.09, -95.71, "US", "USA"),
    (-14.23, -51.92, "BR", "Brazil"),
    (20.59, 78.96, "IN", "India"),
    (51.16, 10.45, "DE", "Germany"),
    (36.20, 138.25, "JP", "Japan"),
    (-25.27, 133.77, "AU", "Australia"),
    (23.42, 53.84, "AE", "UAE"),
    (46.22, 2.21, "FR", "France")
]

class AttackSimulatorService:
    def generate_attack(self) -> Dict:
        """Generates a single random attack event."""
        # Pick a random source
        lat, lng, cc, country = random.choice(HOTSPOTS)
        
        # Add some jitter to coordinates so dots don't pile up exactly
        jitter_lat = lat + random.uniform(-5, 5)
        jitter_lng = lng + random.uniform(-5, 5)
        
        attack_type = random.choice(ATTACK_TYPES)
        
        # Risk color
        severity = "LOW"
        if attack_type in ["SQL Injection", "Ransomware beacon"]:
            severity = "CRITICAL"
        elif attack_type in ["SSH Brute Force", "DDoS Attempt"]:
            severity = "HIGH"
        elif attack_type == "XSS Attempt":
            severity = "MEDIUM"
            
        return {
            "id": random.randint(100000, 999999),
            "timestamp": datetime.now().isoformat(),
            "source_ip": f"{random.randint(1,223)}.{random.randint(0,255)}.{random.randint(0,255)}.{random.randint(0,255)}",
            "source_country": country,
            "source_code": cc,
            "source_lat": jitter_lat,
            "source_lng": jitter_lng,
            "destination_port": random.choice([22, 80, 443, 3306, 53, 8080]),
            "attack_type": attack_type,
            "severity": severity
        }

simulator = AttackSimulatorService()
