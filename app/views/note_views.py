from django.shortcuts import render
from app.jwt_required import jwt_required

@jwt_required
def note_page(request):
    return render(request, "note/note.html")
