from django.contrib import admin
from django.urls import path
from ninja import NinjaAPI
from app.controllers.auth_controller import router as auth_router
from app.controllers.note_controller import note_router
from app.controllers.agent_controller import agent_router
from app.views import auth_views, note_views

# 建立 API
api = NinjaAPI(
    title="My Project API",     
    description="API",  
    version="1.0.0",            
)

# 加入 router
api.add_router("/auth/", auth_router)
api.add_router("/note/", note_router)
api.add_router("/agent/", agent_router)  # RAG agent endpoints  

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", api.urls),
    path("login/", auth_views.login_page, name="login"),
    path("sign/", auth_views.sign_page, name="sign"),
    
    path("", note_views.note_page, name="home"),
]
