from ninja import Router
from typing import List
import logging
from app.services.note_service import NoteService
from app.services.agent_service import AgentService
from app.dtos.common_dto import CommonResponse
from app.dtos.note_dto import NoteCreateDTO, NoteUpdateDTO, NoteDTO
from app.auth import JWTAuth

# 設置日誌記錄器
logger = logging.getLogger(__name__)

note_router = Router(tags=["notes"])


# 取得所有筆記
@note_router.get("/", response=CommonResponse[List[NoteDTO]], auth=JWTAuth())
def list_notes(request):
    user = request.auth
    notes = NoteService.list_notes(user)
    return CommonResponse(success=True, message="Notes fetched", data=[NoteDTO.from_orm(n) for n in notes])


# 建立筆記
@note_router.post("/", response=CommonResponse[NoteDTO], auth=JWTAuth())
def create_note(request, data: NoteCreateDTO):
    user = request.auth
    logger.info(f"Creating note for user {user.id}: {data.title}")
    
    try:
        # 1. 創建普通筆記（存儲在 SQLite）
        note = NoteService.create_note(user, data.title, data.content)
        logger.info(f"Successfully created regular note with ID: {note.id}")
        
        # 2. 創建 RAG embedding 筆記（存儲在 PostgreSQL）並傳入 note_id
        try:
            agent_note = AgentService.create_note_with_rag(
                user, data.title, data.content, note_id=note.id
            )
            logger.info(f"Successfully created RAG note with ID: {agent_note.id}, linked to note ID: {note.id}")
        except Exception as e:
            logger.warning(f"Failed to create RAG embedding for note {note.id}: {str(e)}")
            # 不讓 RAG 失敗影響主筆記創建
        
        return CommonResponse(
            success=True, 
            message="Note created with embedding",
            data=NoteDTO.from_orm(note)
        )
        
    except Exception as e:
        logger.error(f"Failed to create note: {str(e)}")
        return CommonResponse(
            success=False, 
            message=f"Failed to create note: {str(e)}"
        )


# 更新筆記
@note_router.put("/{note_id}", response=CommonResponse[NoteDTO], auth=JWTAuth())
def update_note(request, note_id: int, data: NoteUpdateDTO):
    user = request.auth
    note = NoteService.update_note(user, note_id, data.title, data.content)
    if not note:
        return CommonResponse(success=False, message="Note not found or not authorized")
    return CommonResponse(success=True, message="Note updated", data=NoteDTO.from_orm(note))


# 刪除筆記
@note_router.delete("/{note_id}", response=CommonResponse, auth=JWTAuth())
def delete_note(request, note_id: int):
    user = request.auth
    success = NoteService.delete_note(user, note_id)
    if not success:
        return CommonResponse(success=False, message="Note not found or not authorized")
    return CommonResponse(success=True, message="Note deleted")
