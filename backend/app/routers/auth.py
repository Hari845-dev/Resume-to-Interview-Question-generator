from fastapi import APIRouter, Depends

from app.schemas.auth import TokenResponse, UserLogin, UserRegister
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=TokenResponse)
async def register(data: UserRegister):
    return await AuthService().register(data)


@router.post("/login", response_model=TokenResponse)
async def login(data: UserLogin):
    return await AuthService().login(data)
