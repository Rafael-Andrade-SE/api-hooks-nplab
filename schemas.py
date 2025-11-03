from pydantic import BaseModel
from typing import List

class ValidatedWorkItem(BaseModel):
    id: int
    event_type: str
    title: str
    assigned_to: str
    description: str
    objective: str
    acceptance_criteria: str
    qtd_licencas: int
    created_by: str
    created_date: str
    url: str
    recent_comments: List[str] = []