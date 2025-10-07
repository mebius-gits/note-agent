from ninja import Schema

# Sign In (註冊) DTO
class SignInDTO(Schema):
    username: str
    email: str
    password: str

# Login (登入) DTO
class LoginDTO(Schema):
    email: str
    password: str

# JWT Token DTO
class TokenDTO(Schema):
    access: str
    refresh: str

# 使用者資料 DTO
class AuthDTO(Schema):
    username: str
    email: str
