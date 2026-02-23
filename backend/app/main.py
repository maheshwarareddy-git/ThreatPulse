from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi.exceptions import RequestValidationError

from app.core.config import settings
from app.core.exceptions import (
    global_exception_handler, 
    http_exception_handler, 
    validation_exception_handler
)
from app.core.logging import setup_logging
from app.api.v1.api import api_router

# Setup Logging
setup_logging()

def get_application() -> FastAPI:
    application = FastAPI(
        title=settings.PROJECT_NAME,
        openapi_url=f"{settings.API_V1_STR}/openapi.json",
        debug=settings.DEBUG,
    )

    # Middleware
    application.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Startup Events
    @application.on_event("startup")
    async def on_startup():
        from app.core.database import init_db
        from app.services.scheduler import start_scheduler
        await init_db()
        start_scheduler()

    # Exception Handlers
    application.add_exception_handler(Exception, global_exception_handler)
    application.add_exception_handler(StarletteHTTPException, http_exception_handler)
    application.add_exception_handler(RequestValidationError, validation_exception_handler)

    # Routers
    application.include_router(api_router, prefix=settings.API_V1_STR)

    # Static Files & Frontend (Serve React/HTML)
    from fastapi.staticfiles import StaticFiles
    import os

    # Root of the project (threatpulse/)
    # backend/app/main.py -> ../../frontend
    # Adjusted path: c:\Users\...\threatpulse\backend\app\main.py -> up 3 levels to threatpulse, then frontend
    # But wait, backend is in threatpulse/backend. frontend is threatpulse/frontend.
    # We are in app/main.py. So .. is backend, ../.. is threatpulse.
    
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")
    
    if os.path.exists(FRONTEND_DIR):
        application.mount("/static", StaticFiles(directory=os.path.join(FRONTEND_DIR, "static")), name="static")
        
        # Serve index.html or other pages
        # For simplicity in this structure, we can just mount the whole frontend as root?
        # Or serving specific HTML files.
        # Let's mount the root to serve static htmls if we are just doing simple html
        application.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
    
    return application

app = get_application()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
