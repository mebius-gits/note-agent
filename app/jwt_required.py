from django.shortcuts import redirect
from rest_framework_simplejwt.tokens import AccessToken

def jwt_required(view_func):
    def wrapper(request, *args, **kwargs):
        token = request.COOKIES.get("access_token")
        if token:
            try:
                AccessToken(token)
                return view_func(request, *args, **kwargs)
            except Exception:
                return redirect("/login")
        return redirect("/login")
    return wrapper
