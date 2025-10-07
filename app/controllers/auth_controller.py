from ninja import Router
from app.auth import JWTAuth
from app.dtos.auth_dto import (
    SignInDTO, LoginDTO, AuthDTO, TokenDTO
)
from app.dtos.common_dto import CommonResponse
from app.services.auth_service import AuthService

router = Router(tags=["auth"])

# Sign In (註冊)
@router.post("/sign", response=CommonResponse)
def sign_in(request, data: SignInDTO):
    user, error = AuthService.sign_in(data.username, data.email, data.password)
    if error:
        return CommonResponse(success=False, message=error)
    return CommonResponse(success=True, message="User created successfully")

# Login (登入)
@router.post("/login", response=CommonResponse[TokenDTO])
def login(request, data: LoginDTO):
    token = AuthService.login(data.email, data.password)
    if not token:
        return CommonResponse(success=False, message="Invalid credentials")
    return CommonResponse(success=True, message="Login successful", data=token.dict())

@router.get("/profile", response=CommonResponse[AuthDTO], auth=JWTAuth())
def profile(request):
    user = request.auth
    
    profile = AuthService.get_auth(user)

    return CommonResponse(success=True, message="Profile fetched", data=profile)
