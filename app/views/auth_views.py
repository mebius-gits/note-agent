from django.shortcuts import render

def login_page(request):
    return render(request, "auth/login.html")

def sign_page(request):
    return render(request, "auth/sign.html")