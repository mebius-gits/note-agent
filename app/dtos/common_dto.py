from typing import Generic, TypeVar, Optional
from ninja import Schema
from pydantic import BaseModel

T = TypeVar("T")

class CommonResponse(BaseModel, Generic[T]):
    success: bool
    message: str
    data: Optional[T] = None

    class Config:
        from_attributes = True
