import asyncio
import aiohttp
import random
from datetime import datetime
import json

THREATPULSE_URL = "http://localhost:8000/api/v1/attacks"

usernames = ["root", "admin", "ubuntu", "test", "user"]
passwords = ["123456", "password", "admin", "root", "12345678", "qwerty", "123456789", "letmein", "1234"]
ips = [
    "185.220.101.15", # Germany
    "103.55.147.89",  # India
    "45.93.20.45",    # Russia
    "114.114.114.114",# China
    "8.8.8.8",        # US
    "177.210.12.3",   # Brazil
    "82.165.122.14"   # UK
]

async def simulate_attack():
    username = random.choice(usernames)
    password = random.choice(passwords)
    ip = random.choice(ips)
    
    attack_data = {
        "timestamp": datetime.utcnow().isoformat() + 'Z',
        "source_ip": ip,
        "username": username,
        "password": password,
        "attack_type": "SSH Brute Force",
        "target_port": 22,
        "severity": "CRITICAL" if username in ["root", "admin"] else "MEDIUM",
        "honeypot": True
    }
    
    print(f"[!] SIMULATING LOGIN ATTEMPT: {username}:{password} from {ip}")
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(THREATPULSE_URL, json=attack_data, timeout=5) as response:
                if response.status == 200:
                    print(f"[✓] Sent to ThreatPulse: {username} from {ip}")
                else:
                    print(f"[✗] Failed to send: HTTP {response.status}")
    except Exception as e:
        print(f"[✗] Connection error: {e}")

async def main():
    print("=" * 60)
    print("ThreatPulse LOCAL Simulator Starting...")
    print(f"[*] Sending attacks to: {THREATPULSE_URL}")
    print("[*] Dashboard update should show 'TARGET LIVE HONEYPOT DATA' banner")
    print("=" * 60)
    
    try:
        while True:
            await simulate_attack()
            # Random wait between 2 and 5 seconds
            await asyncio.sleep(random.uniform(2, 5))
    except KeyboardInterrupt:
        print("\n[!] Simulator stopped by user")

if __name__ == "__main__":
    asyncio.run(main())
