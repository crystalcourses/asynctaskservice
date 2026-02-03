from typing import Optional
from pydantic import BaseModel


class TaskCreate(BaseModel):
    payload: str


class TaskCreated(BaseModel):
    task_id: str


class TaskStatusResponse(BaseModel):
    task_id: str
    status: str
    result: Optional[str] = None