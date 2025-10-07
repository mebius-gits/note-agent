from app.repositories.note_repo import NoteRepository
from django.contrib.auth.models import User
from app.models.note import Note


class NoteService:
    @staticmethod
    def create_note(user: User, title: str, content: str) -> Note:
        return NoteRepository.create_note(title, content, user)

    @staticmethod
    def list_notes(user: User) -> list[Note]:
        return NoteRepository.get_all_notes_by_user(user)

    @staticmethod
    def get_note(user: User, note_id: int) -> Note | None:
        return NoteRepository.get_note_by_id(note_id, user)

    @staticmethod
    def update_note(user: User, note_id: int, title: str, content: str) -> Note | None:
        note = NoteRepository.get_note_by_id(note_id, user)
        if not note:
            return None
        return NoteRepository.update_note(note, title, content)

    @staticmethod
    def delete_note(user: User, note_id: int) -> bool:
        note = NoteRepository.get_note_by_id(note_id, user)
        if not note:
            return False
        
        # First delete from SQLite
        NoteRepository.delete_note(note)
        
        # Also delete the RAG embedding from PostgreSQL
        try:
            from app.services.agent_service import AgentService
            AgentService.delete_note_by_note_id(user, note_id)
        except Exception as e:
            print(f"Warning: Failed to delete RAG embedding for note {note_id}: {str(e)}")
            # Don't fail the main delete operation if RAG delete fails
        
        return True
