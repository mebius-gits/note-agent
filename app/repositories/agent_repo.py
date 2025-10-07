import requests
import numpy as np
import os
from typing import List, Tuple, Optional
from django.contrib.auth.models import User
from django.db import connections
from app.models.agent_note import AgentNote


class AgentRepository:
    """
    Repository for RAG agent functionality using PostgreSQL with pgvector extension.
    Handles CRUD operations and vector similarity search for note embeddings.
    """
    
    # GitHub API configuration
    GITHUB_TOKEN = os.getenv('GITHUB_TOKEN')
    EMBED_URL = "https://models.github.ai/inference/embeddings"
    
    @staticmethod
    def get_embedding(text: str) -> List[float]:
        """
        Get embedding for text using GitHub's text-embedding-3-large model.
        Returns a 3072-dimensional embedding vector.
        """
        if not AgentRepository.GITHUB_TOKEN:
            raise ValueError("GITHUB_TOKEN environment variable is not set")
            
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {AgentRepository.GITHUB_TOKEN}"
        }
        data = {"model": "openai/text-embedding-3-large", "input": text}
        
        response = requests.post(AgentRepository.EMBED_URL, headers=headers, json=data)
        response.raise_for_status()
        
        embedding = response.json()["data"][0]["embedding"]
        if not isinstance(embedding, list):
            raise ValueError("Embedding must be a list of floats")
        if len(embedding) != 3072:
            raise ValueError(f"Embedding must have length 3072, got {len(embedding)}")
        
        return embedding
    
    @staticmethod
    def normalize_embedding(embedding: List[float]) -> List[float]:
        """
        Normalize embedding to unit vector for better cosine similarity computation.
        """
        arr = np.array(embedding, dtype=np.float32)
        norm = np.linalg.norm(arr)
        if norm == 0:
            return embedding
        return (arr / norm).tolist()
    
    @staticmethod
    def create_note_with_embedding(user: User, title: str, content: str, note_id: Optional[int] = None) -> AgentNote:
        """Create a new note with vector embedding for RAG functionality."""
        # Generate embedding for the content
        embedding = AgentRepository.get_embedding(content)
        normalized_embedding = AgentRepository.normalize_embedding(embedding)
        
        # Convert embedding to string format for SQL
        embed_str = "[" + ",".join(map(str, normalized_embedding)) + "]"
        
        # Use raw SQL to insert the note with proper vector type
        from django.db import connections
        postgres_conn = connections['postgres']
        
        with postgres_conn.cursor() as cursor:
            sql = """
            INSERT INTO user_notes (user_id, title, content, note_id, create_time, update_time, embed)
            VALUES (%s, %s, %s, %s, NOW(), NOW(), %s::vector)
            RETURNING id, user_id, title, content, note_id, create_time, update_time;
            """
            cursor.execute(sql, [user.id, title, content, note_id, embed_str])
            row = cursor.fetchone()
            
            if row:
                # Create AgentNote object from returned data
                note = AgentNote(
                    id=row[0],
                    user_id=row[1],
                    title=row[2],
                    content=row[3],
                    note_id=row[4],
                    create_time=row[5],
                    update_time=row[6],
                    embed=normalized_embedding  # Store as list for Django model
                )
                note.user = user  # Set the user object
                return note
            else:
                raise ValueError("Failed to create note in database")
    
    
    @staticmethod
    def get_all_notes_by_user(user: User) -> List[AgentNote]:
        """Get all notes for a specific user ordered by creation time."""
        return list(AgentNote.objects.using('postgres').filter(user=user).order_by("-create_time"))
    
    @staticmethod
    def get_note_by_id(note_id: int, user: User) -> Optional[AgentNote]:
        """Get a specific note by ID for a user."""
        try:
            return AgentNote.objects.using('postgres').get(id=note_id, user=user)
        except AgentNote.DoesNotExist:
            return None
    
    @staticmethod
    def delete_note_by_note_id(user: User, note_id: int) -> bool:
        """Delete RAG note by the original note ID."""
        from django.db import connections
        postgres_conn = connections['postgres']
        
        try:
            with postgres_conn.cursor() as cursor:
                sql = """
                DELETE FROM user_notes 
                WHERE user_id = %s AND note_id = %s
                """
                cursor.execute(sql, [user.id, note_id])
                return cursor.rowcount > 0
        except Exception as e:
            print(f"Error deleting RAG note: {str(e)}")
            return False
    
    @staticmethod
    def search_similar_notes(query_embedding: List[float], user_id: int, top_k: int = 10) -> List[Tuple]:
        """Search for similar notes using cosine similarity with pgvector."""
        # Validate and normalize embedding
        if not query_embedding or len(query_embedding) != 3072:
            return []
        
        normalized_embedding = AgentRepository.normalize_embedding(query_embedding)
        embed_str = "[" + ",".join(map(str, normalized_embedding)) + "]"
        
        # Search using pgvector cosine similarity
        sql = """
        SELECT id, user_id, note_id, title, content, create_time,
               1 - (embed <=> %s::vector) AS similarity
        FROM user_notes
        WHERE user_id = %s
        ORDER BY embed <=> %s::vector
        LIMIT %s;
        """
        
        results = []
        from django.db import connections
        postgres_conn = connections['postgres']
        
        with postgres_conn.cursor() as cursor:
            cursor.execute(sql, [embed_str, user_id, embed_str, top_k])
            rows = cursor.fetchall()
            
            for row in rows:
                note_data = {
                    'id': row[0],
                    'user_id': row[1], 
                    'note_id': row[2],
                    'title': row[3],
                    'content': row[4],
                    'create_time': row[5]
                }
                results.append((note_data, float(row[6])))
        
        return results
    
    @staticmethod
    def delete_all_user_notes(user_id: int) -> int:
        """Delete all notes for a specific user. Returns count of deleted notes."""
        from django.db import connections
        
        with connections['agent_db'].cursor() as cursor:
            cursor.execute(
                "DELETE FROM user_notes WHERE user_id = %s",
                [user_id]
            )
            return cursor.rowcount
    
    @staticmethod
    def update_note_with_embedding(note: AgentNote, title: str, content: str) -> AgentNote:
        """Update a note and regenerate its embedding."""
        # Generate new embedding for updated content
        embedding = AgentRepository.get_embedding(content)
        normalized_embedding = AgentRepository.normalize_embedding(embedding)
        
        # Update the note using raw SQL
        from django.db import connections
        with connections['postgres'].cursor() as cursor:
            cursor.execute("""
                UPDATE user_notes 
                SET title = %s, content = %s, embed = %s
                WHERE id = %s
            """, [title, content, normalized_embedding, note.id])
        
        # Update the in-memory object
        note.title = title
        note.content = content
        note.embed = normalized_embedding
        
        return note
    
    @staticmethod
    def delete_note(note: AgentNote) -> None:
        """Delete a note."""
        note.delete()
    
    @staticmethod
    def get_notes_count_by_user(user: User) -> int:
        """Get the total count of notes for a user."""
        return AgentNote.objects.using('postgres').filter(user=user).count()
