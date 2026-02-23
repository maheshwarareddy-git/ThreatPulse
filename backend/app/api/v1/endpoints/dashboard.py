from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Request, Depends, BackgroundTasks
from typing import List, Dict
import asyncio
from datetime import datetime
import structlog
from app.services.ip_reputation import get_ip_geolocation
from app.services.email import send_high_severity_alert
from app.models.honeypot import HoneypotAttack
from app.core.database import get_session
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select, col

router = APIRouter()
logger = structlog.get_logger()

# Maintain generic in-memory list for instant dashboard feed without hitting DB continuously, and websockets
recent_attacks_cache = []
connected_websockets = []

@router.post("/attacks")
async def receive_attack(
    request: Request,
    background_tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_session)
):
    """
    Receive attack data from honeypot, store to DB, broadcast to WS, and send alerts
    """
    try:
        attack_data = await request.json()
        logger.info("honeypot_attack_received", source_ip=attack_data.get('source_ip'))
        
        # Add geolocation if not present
        if 'source_lat' not in attack_data:
            geo = await get_ip_geolocation(attack_data.get('source_ip'))
            attack_data.update(geo)
            
        # Write to Database
        db_attack = HoneypotAttack(
            timestamp=attack_data.get("timestamp", datetime.utcnow().isoformat() + "Z"),
            source_ip=attack_data.get("source_ip", "Unknown"),
            source_country=attack_data.get("source_country", geo.get("source_country", "Unknown") if 'geo' in locals() else "Unknown"),
            source_code=attack_data.get("source_code", geo.get("source_code", "un") if 'geo' in locals() else "un"),
            city=attack_data.get("city", geo.get("city", "Unknown") if 'geo' in locals() else "Unknown"),
            source_lat=attack_data.get("source_lat", geo.get("source_lat", 0.0) if 'geo' in locals() else 0.0),
            source_lng=attack_data.get("source_lng", geo.get("source_lng", 0.0) if 'geo' in locals() else 0.0),
            org=attack_data.get("org", geo.get("org", "Unknown") if 'geo' in locals() else "Unknown"),
            asn=attack_data.get("asn", geo.get("asn", "Unknown") if 'geo' in locals() else "Unknown"),
            username=attack_data.get("username", "Unknown"),
            password=attack_data.get("password", "Unknown"),
            attack_type=attack_data.get("attack_type", "SSH Brute Force"),
            target_port=attack_data.get("target_port", 22),
            severity=attack_data.get("severity", "MEDIUM")
        )
        session.add(db_attack)
        await session.commit()
        await session.refresh(db_attack)
        
        # Check severity for email alert (CRITICAL or HIGH)
        if db_attack.severity in ["CRITICAL", "HIGH"]:
            background_tasks.add_task(send_high_severity_alert, attack_data)
        
        # Update Cache
        recent_attacks_cache.append(attack_data)
        if len(recent_attacks_cache) > 1000:
            recent_attacks_cache.pop(0)
            
        # Broadcast WS
        to_remove = []
        for ws in connected_websockets:
            try:
                await ws.send_json(attack_data)
            except Exception as e:
                to_remove.append(ws)
        
        for ws in to_remove:
            connected_websockets.remove(ws)
            
        return {"status": "success", "message": "Attack logged"}
    except Exception as e:
        logger.error("attack_process_error", error=str(e))
        return {"status": "error", "message": str(e)}

@router.get("/attacks/recent")
async def get_recent_attacks(
    limit: int = 100,
    session: AsyncSession = Depends(get_session)
):
    """
    Get recent attacks for dashboard, optionally querying from DB.
    Using cache for instantaneous speed if populated, fallback to DB
    """
    if not recent_attacks_cache:
        # Load from DB if memory cache is empty
        query = select(HoneypotAttack).order_by(col(HoneypotAttack.created_at).desc()).limit(limit)
        result = await session.exec(query)
        db_attacks = result.all()
        return {
            "attacks": [dict(att) for att in db_attacks],
            "total": len(db_attacks),
            "real_data": True
        }
    
    return {
        "attacks": recent_attacks_cache[-limit:],
        "total": len(recent_attacks_cache),
        "real_data": True
    }

@router.websocket("/ws/attacks")
async def websocket_attacks(websocket: WebSocket):
    await websocket.accept()
    connected_websockets.append(websocket)
    logger.info("websocket_connected", total=len(connected_websockets))
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        if websocket in connected_websockets:
            connected_websockets.remove(websocket)
        logger.info("websocket_disconnected", total=len(connected_websockets))
    except Exception as e:
        if websocket in connected_websockets:
            connected_websockets.remove(websocket)
        logger.error("websocket_error", error=str(e))
