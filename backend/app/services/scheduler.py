import asyncio
from datetime import datetime, timedelta
import structlog
from sqlmodel import select
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.core.database import engine
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.schedule import Schedule
from app.models.scan_history import ScanHistory
from app.models.user import User
from app.services.url_scanner import perform_full_scan
from app.schemas.scan import URLScanRequest
from app.services.email_service import send_email

logger = structlog.get_logger()
scheduler = AsyncIOScheduler()

async def run_scheduled_scans():
    """
    Checks the database for due schedules and runs them.
    Currently only supports URL scans.
    """
    logger.info("running_scheduled_scans")
    async with AsyncSession(engine) as session:
        # Get active schedules
        statement = select(Schedule).where(Schedule.is_active == True)
        result = await session.execute(statement)
        schedules = result.scalars().all()
        
        now = datetime.utcnow()
        for sched in schedules:
            due = False
            if sched.last_run is None:
                due = True
            else:
                if sched.frequency == "daily" and now >= sched.last_run + timedelta(days=1):
                    due = True
                elif sched.frequency == "weekly" and now >= sched.last_run + timedelta(weeks=1):
                    due = True
                elif sched.frequency == "monthly" and now >= sched.last_run + timedelta(days=30):
                    due = True
            
            if due:
                try:
                    logger.info("executing_schedule", schedule_id=sched.id, target=sched.target)
                    if sched.scan_type == "url":
                        req = URLScanRequest(url=sched.target)
                        scan_result = await perform_full_scan(req)
                        
                        # Save to history
                        history = ScanHistory(
                            user_id=sched.user_id,
                            scan_type="url",
                            target=sched.target,
                            risk_score=scan_result.final_risk_score,
                            risk_level=scan_result.risk_level,
                            result_json=scan_result.model_dump_json()
                        )
                        session.add(history)
                        
                        sched.last_run = now
                        await session.commit()
                        logger.info("scheduled_scan_success", schedule_id=sched.id)
                        
                        # Trigger Email Alert if Risk is High
                        if scan_result.final_risk_score >= 40:
                            user = await session.get(User, sched.user_id)
                            if user and user.email:
                                await send_email(
                                    to_email=user.email,
                                    subject=f"[CRITICAL ALERT] Vulnerability found on {sched.target}",
                                    template_name="critical_alert.html",
                                    context={
                                        "target": sched.target,
                                        "risk_score": scan_result.final_risk_score,
                                        "scan_type": "url",
                                        "scan_time": now.strftime("%Y-%m-%d %H:%M:%S UTC"),
                                        "risk_level": scan_result.risk_level,
                                        "dashboard_url": "http://localhost:8000/history.html",
                                        "current_year": now.year
                                    }
                                )
                                logger.info("critical_alert_email_queued", user_id=user.id, target=sched.target)
                                
                except Exception as e:
                    logger.error("scheduled_scan_failed", schedule_id=sched.id, error=str(e))
                    await session.rollback()

def start_scheduler():
    scheduler.add_job(run_scheduled_scans, 'interval', minutes=1, id="scheduled_scans_job", replace_existing=True)
    scheduler.start()
    logger.info("scheduler_started")
