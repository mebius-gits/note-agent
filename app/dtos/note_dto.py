from ninja import Schema
from datetime import datetime


class NoteCreateDTO(Schema):
    title: str
    content: str


class NoteUpdateDTO(Schema):
    title: str
    content: str


class NoteDTO(Schema):
    id: int
    title: str
    content: str
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True
