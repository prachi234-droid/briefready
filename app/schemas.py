from typing import List, Literal, Optional
from pydantic import BaseModel, Field

Category = Literal["deliverable", "pages", "features", "deadline", "budget", "content", "platform", "constraint"]

class LLMItem(BaseModel):
    category: Category
    label: Literal["Confirmed", "Unclear"]
    value: str = Field(max_length=200)
    quote: str = Field(min_length=1, max_length=300)
    question: Optional[str] = Field(default=None, max_length=300)

class LLMResult(BaseModel):
    items: List[LLMItem]

class AnalyzeRequest(BaseModel):
    text: str = Field(min_length=5, max_length=8000)
