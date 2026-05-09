from pydantic import BaseModel
from typing import Optional


class Task(BaseModel):
    task: str
    owner: Optional[str] = None
    deadline: Optional[str] = None