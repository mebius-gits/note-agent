import requests
import os
from typing import List, Tuple, Optional
from django.contrib.auth.models import User
from app.repositories.agent_repo import AgentRepository
from app.models.agent_note import AgentNote


class AgentService:
    """
    Service layer for RAG agent functionality.
    Handles business logic for note management with vector embeddings and semantic search.
    """
    
    # GitHub Models API configuration
    GITHUB_TOKEN = os.getenv('GITHUB_TOKEN')
    CHAT_API_URL = "https://models.github.ai/inference/chat/completions"
    
    @staticmethod
    def call_github_model(messages: List[dict], model: str = "gpt-4o-mini") -> str:
        """Call GitHub Models API to get AI response."""
        if not AgentService.GITHUB_TOKEN:
            raise ValueError("GITHUB_TOKEN environment variable is not set")
            
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {AgentService.GITHUB_TOKEN}"
        }
        
        data = {
            "model": model,
            "messages": messages,
            "max_tokens": 1000,
            "temperature": 0.7
        }
        
        response = requests.post(AgentService.CHAT_API_URL, headers=headers, json=data)
        response.raise_for_status()
        
        result = response.json()
        return result["choices"][0]["message"]["content"]
    
    @staticmethod
    def generate_embedding(text: str) -> List[float]:
        """Generate embedding for text using GitHub Models API."""
        return AgentRepository.get_embedding(text)
    
    @staticmethod
    def create_note_with_rag(user: User, title: str, content: str, note_id: Optional[int] = None) -> AgentNote:
        """Create a new note with RAG capabilities (vector embedding)."""
        # Validate input
        if not title or not content or not title.strip() or not content.strip():
            raise ValueError("Title and content are required")
        
        # Create note with embedding and save note_id reference
        note = AgentRepository.create_note_with_embedding(
            user, title.strip(), content.strip(), note_id=note_id
        )
        return note
    
    @staticmethod
    def delete_note_by_note_id(user: User, note_id: int) -> bool:
        """Delete RAG note by the original note ID."""
        try:
            return AgentRepository.delete_note_by_note_id(user, note_id)
        except Exception as e:
            print(f"Error deleting RAG note for note_id {note_id}: {str(e)}")
            return False
    
    @staticmethod
    def get_user_notes_count(user: User) -> int:
        """Get the total number of notes for a specific user."""
        return AgentRepository.get_notes_count_by_user(user)
    
    @staticmethod
    def get_user_notes(user: User) -> List[AgentNote]:
        """Get all notes for a user."""
        return AgentRepository.get_all_notes_by_user(user)
    
    @staticmethod
    def get_note(user: User, note_id: int) -> Optional[AgentNote]:
        """Get a specific note by ID for a user."""
        return AgentRepository.get_note_by_id(note_id, user)
    
    @staticmethod
    def search_notes_by_query(user: User, query: str, top_k: int = 10) -> List[Tuple[AgentNote, float]]:
        """Search for notes using semantic similarity with embeddings."""
        if not query.strip():
            return []
        
        if top_k <= 0:
            top_k = 10
        
        # Generate embedding for search query
        query_embedding = AgentService.generate_embedding(query.strip())
        if not query_embedding:
            return []
        
        # Search using vector similarity
        agent_repository = AgentRepository()
        search_results = agent_repository.search_similar_notes(
            query_embedding=query_embedding,
            user_id=user.id,
            top_k=top_k
        )
        
        if not search_results:
            return []
        
        # Convert results to AgentNote objects
        validated_results = []
        for note_data, similarity_score in search_results:
            try:
                agent_note = AgentNote(
                    id=note_data['id'],
                    user_id=note_data['user_id'],
                    note_id=note_data['note_id'],
                    title=note_data['title'],
                    content=note_data['content'],
                    create_time=note_data['create_time']
                )
                validated_results.append((agent_note, similarity_score))
            except Exception:
                continue
        
        return validated_results
    
    @staticmethod
    def update_note_with_rag(user: User, note_id: int, title: str, content: str) -> Optional[AgentNote]:
        """Update a note and regenerate its embedding."""
        note = AgentRepository.get_note_by_id(note_id, user)
        if not note:
            return None
        return AgentRepository.update_note_with_embedding(note, title, content)
    
    @staticmethod
    def delete_note(user: User, note_id: int) -> bool:
        """Delete a note."""
        note = AgentRepository.get_note_by_id(note_id, user)
        if not note:
            return False
        AgentRepository.delete_note(note)
        return True
    
    @staticmethod
    def generate_answer_from_context(user: User, question: str, max_context_notes: int = 5) -> str:
        """Generate an answer using RAG with user's notes."""
        if not question.strip():
            return "Please ask me a specific question!"
        
        # Search for relevant notes using embedding similarity
        similar_notes = AgentService.search_notes_by_query(user, question.strip(), max_context_notes)
        
        if not similar_notes:
            user_notes_count = AgentService.get_user_notes_count(user)
            return f"I don't have any relevant notes to help answer your question. You currently have {user_notes_count} note(s) in total."
        
        # Filter notes by similarity threshold and prepare context
        context_notes = []
        similarity_threshold = 0.15
        
        for note, similarity in similar_notes:
            if similarity > similarity_threshold:
                context_notes.append({
                    'title': note.title,
                    'content': note.content,
                    'similarity': similarity
                })
        
        if not context_notes:
            return f"Found {len(similar_notes)} note(s) but none were similar enough to your question."
        
        # Build context for AI
        context_text = ""
        for i, note in enumerate(context_notes, 1):
            context_text += f"=== Note {i}: {note['title']} ===\n"
            context_text += f"Content: {note['content']}\n\n"
        
        # Call AI with context
        system_prompt = "You are a helpful AI assistant that answers questions based ONLY on the user's personal notes provided below. Use the information from the notes to provide accurate, helpful answers."
        
        user_prompt = f"Question: {question}\n\nMy Personal Notes:\n{context_text}\n\nPlease provide a helpful answer based on these notes."
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        try:
            ai_response = AgentService.call_github_model(messages, model="gpt-4o-mini")
            return ai_response + f"\n\n---\n*Answer based on {len(context_notes)} relevant note(s)*"
            
        except Exception as e:
            # Fallback response
            fallback_response = f"**Question:** {question}\n\n**Found in your notes:**\n\n"
            for i, note in enumerate(context_notes[:3], 1):
                fallback_response += f"**{i}. {note['title']}**\n{note['content'][:200]}...\n\n"
            return fallback_response + f"*Found {len(context_notes)} relevant note(s)*"
    
    @staticmethod
    def chat_with_ai(user_message: str) -> str:
        """
        Simple chat with AI without using notes context.
        
        Args:
            user_message: The user's message
            
        Returns:
            str: AI response
        """
        try:
            # Create messages for simple chat
            messages = [
                {
                    "role": "system",
                    "content": "You are a helpful AI assistant. Please provide helpful and accurate responses to user questions. Be concise but informative."
                },
                {
                    "role": "user", 
                    "content": user_message
                }
            ]
            
            # Call GitHub Models API
            try:
                ai_response = AgentService.call_github_model(messages)
                return ai_response
                
            except requests.RequestException:
                return "Sorry, I'm currently unable to process your request. Please try again later."
            
        except Exception:
            return "I apologize, but I encountered an error while processing your message."
    
    @staticmethod
    def get_note_recommendations(user: User, current_note_id: int, top_k: int = 5) -> List[Tuple[AgentNote, float]]:
        """Get recommendations for similar notes based on a current note."""
        current_note = AgentRepository.get_note_by_id(current_note_id, user)
        if not current_note:
            return []
        
        # Use the current note's content to find similar notes
        similar_notes = AgentService.search_notes_by_query(user, current_note.content, top_k + 1)
        
        # Filter out the current note itself and return top_k results
        recommendations = [(note, score) for note, score in similar_notes if note.id != current_note_id]
        return recommendations[:top_k]
