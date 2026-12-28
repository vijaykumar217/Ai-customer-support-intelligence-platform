

from fastapi import APIRouter

from backend.app.config.settings import get_settings

settings = get_settings()

router = APIRouter()


@router.get("/")
def root():
    return {
        "message": f"{settings.app_name} API is running",
        "version": "1.0.0",
    }


@router.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": settings.app_name,
    }
