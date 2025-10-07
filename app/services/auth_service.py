from django.contrib.auth import get_user_model, authenticate
from rest_framework_simplejwt.tokens import RefreshToken
from app.dtos.auth_dto import TokenDTO, AuthDTO

User = get_user_model()

class AuthService:

    @staticmethod
    def sign_in(username: str, email: str, password: str):
        # 檢查 email 是否已被註冊
        if User.objects.filter(email=email).exists():
            return None, "Email already registered"

        # 建立新使用者
        user = User.objects.create_user(username=username, email=email, password=password)
        return user, None

    @staticmethod
    def login(email: str, password: str) -> TokenDTO | None:
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return None

        user = authenticate(username=user.username, password=password)
        if not user:
            return None

        refresh = RefreshToken.for_user(user)
        return TokenDTO(access=str(refresh.access_token), refresh=str(refresh))

    @staticmethod
    def get_auth(user) -> AuthDTO:
        return AuthDTO(username=user.username, email=user.email)
