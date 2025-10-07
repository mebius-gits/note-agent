from app.models.note import Note
from django.contrib.auth.models import User


class NoteRepository:
    @staticmethod
    def create_note(title: str, content: str, author: User) -> Note:
        return Note.objects.create(title=title, content=content, author=author)

    @staticmethod
    def get_all_notes_by_user(user: User) -> list[Note]:
        return Note.objects.filter(author=user).order_by("-created_at")

    @staticmethod
    def get_note_by_id(note_id: int, user: User) -> Note | None:
        try:
            return Note.objects.get(id=note_id, author=user)
        except Note.DoesNotExist:
            return None

    @staticmethod
    def update_note(note: Note, title: str, content: str) -> Note:
        note.title = title
        note.content = content
        note.save()
        return note

    @staticmethod
    def delete_note(note: Note) -> None:
        note.delete()
