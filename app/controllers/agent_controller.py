from ninja import Router
from typing import List
from app.services.agent_service import AgentService
from app.dtos.common_dto import CommonResponse
from app.dtos.note_dto import NoteCreateDTO, NoteUpdateDTO, NoteDTO
from app.auth import JWTAuth
from app.dtos.agent_dto import AgentSearchDTO, AgentSimilarNoteDTO, AgentQueryDTO, AgentResponseDTO


agent_router = Router(tags=["agent"])


@agent_router.post("/notes/", response=CommonResponse[NoteDTO], auth=JWTAuth())
def create_note_with_rag(request, data: NoteCreateDTO):
    """Create a new note with RAG capabilities (vector embedding)"""
    user = request.auth
    try:
        note = AgentService.create_note_with_rag(user, data.title, data.content)
        return CommonResponse(success=True, message="Note created with RAG capabilities", data=NoteDTO.from_orm(note))
    except ValueError as e:
        return CommonResponse(success=False, message=str(e))


@agent_router.get("/notes/", response=CommonResponse[List[NoteDTO]], auth=JWTAuth())
def list_rag_notes(request):
    """Get all notes with RAG capabilities for the user"""
    user = request.auth
    notes = AgentService.get_user_notes(user)
    return CommonResponse(success=True, message="RAG notes fetched", data=[NoteDTO.from_orm(n) for n in notes])


@agent_router.post("/search/", response=CommonResponse[List[AgentSimilarNoteDTO]], auth=JWTAuth())
def search_notes(request, data: AgentSearchDTO):
    """Search notes using semantic similarity"""
    user = request.auth
    try:
        similar_notes = AgentService.search_notes_by_query(user, data.query, data.top_k)
        
        results = []
        for note, similarity in similar_notes:
            results.append(AgentSimilarNoteDTO(
                id=note.id,
                title=note.title,
                content=note.content,
                similarity_score=similarity
            ))
        
        return CommonResponse(
            success=True,
            message=f"Found {len(results)} similar notes",
            data=results
        )
    except ValueError as e:
        return CommonResponse(success=False, message=str(e))


@agent_router.post("/query/", response=CommonResponse[AgentResponseDTO], auth=JWTAuth())
def answer_question(request, data: AgentQueryDTO):
    """Answer a question using RAG with user's notes"""
    user = request.auth
    
    answer = AgentService.generate_answer_from_context(
        user, 
        data.question, 
        data.max_context_notes
    )
    
    # Count how many notes were used for context
    similar_notes = AgentService.search_notes_by_query(user, data.question, data.max_context_notes)
    relevant_count = len([n for n, s in similar_notes if s > 0.3])
    
    response_data = AgentResponseDTO(
        answer=answer,
        relevant_notes_count=relevant_count
    )
    
    return CommonResponse(
        success=True,
        message="Question answered using RAG",
        data=response_data
    )


@agent_router.get("/notes/{note_id}/recommendations/", response=CommonResponse[List[AgentSimilarNoteDTO]], auth=JWTAuth())
def get_note_recommendations(request, note_id: int, top_k: int = 5):
    """Get recommendations for similar notes based on a specific note"""
    user = request.auth
    
    recommendations = AgentService.get_note_recommendations(user, note_id, top_k)
    
    results = []
    for note, similarity in recommendations:
        results.append(AgentSimilarNoteDTO(
            id=note.id,
            title=note.title,
            content=note.content,
            similarity_score=similarity
        ))
    
    return CommonResponse(
        success=True,
        message=f"Found {len(results)} similar notes",
        data=results
    )


@agent_router.put("/notes/{note_id}/", response=CommonResponse[NoteDTO], auth=JWTAuth())
def update_note_with_rag(request, note_id: int, data: NoteUpdateDTO):
    """Update a note and regenerate its embedding"""
    user = request.auth
    try:
        note = AgentService.update_note_with_rag(user, note_id, data.title, data.content)
        if not note:
            return CommonResponse(success=False, message="Note not found or not authorized")
        return CommonResponse(success=True, message="Note updated with RAG capabilities", data=NoteDTO.from_orm(note))
    except ValueError as e:
        return CommonResponse(success=False, message=str(e))


@agent_router.delete("/notes/{note_id}/", response=CommonResponse, auth=JWTAuth())
def delete_rag_note(request, note_id: int):
    """Delete a note with RAG capabilities"""
    user = request.auth
    success = AgentService.delete_note(user, note_id)
    if not success:
        return CommonResponse(success=False, message="Note not found or not authorized")
    return CommonResponse(success=True, message="Note deleted")


@agent_router.get("/stats/", response=CommonResponse, auth=JWTAuth())
def get_user_stats(request):
    """Get user's RAG notes statistics"""
    user = request.auth
    notes_count = AgentService.get_user_notes_count(user)
    
    return CommonResponse(
        success=True,
        message="User statistics fetched",
        data={
            "total_notes": notes_count,
            "user": user.username
        }
    )


@agent_router.post("/chat/", response=CommonResponse, auth=JWTAuth())
def chat_with_ai(request, data: AgentQueryDTO):
    """
    Chat with AI using RAG (Retrieval-Augmented Generation).
    This endpoint:
    1. Searches user's notes using embedding similarity
    2. Uses relevant notes as context for AI response
    3. Returns intelligent answer based on user's personal notes
    """
    try:
        # Use RAG to generate answer based on user's notes
        answer = AgentService.generate_answer_from_context(
            user=request.auth, 
            question=data.question, 
            max_context_notes=data.max_context_notes
        )
        
        return CommonResponse(
            success=True,
            message="RAG chat response generated",
            data={"response": answer}
        )
        
    except Exception as e:
        return CommonResponse(
            success=False,
            message=f"Error generating RAG chat response: {str(e)}"
        )