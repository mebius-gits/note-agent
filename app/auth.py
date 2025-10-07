import jwt
from ninja.security import HttpBearer
from django.contrib.auth import get_user_model
from django.conf import settings
from ninja.errors import HttpError

User = get_user_model()

class JWTAuth(HttpBearer):
    def authenticate(self, request, token):
        try:
            payload = jwt.decode(
                token,
                settings.SECRET_KEY,
                algorithms=["HS256"],  # 你的簽名算法
                options={"verify_exp": True}  # 自動驗證 exp
            )
            user_id = int(payload.get("user_id"))
            user = User.objects.get(id=user_id)
            return user

        except (jwt.ExpiredSignatureError, jwt.InvalidTokenError, User.DoesNotExist):
            return HttpError(401, "Unauthorized")
