from datetime import date
from typing import List, Optional

from pydantic import BaseModel, Field


class Item(BaseModel):
    description: str = Field(min_length=1)
    amount: float = Field(gt=0)


class ApplicationRequest(BaseModel):
    applicant_name: str = Field(min_length=1)
    address: Optional[str] = None
    application_date: date = Field(le=date.today())  # ISO format: YYYY-MM-DD
    is_priority: bool = False
    remarks: Optional[str] = None
    reference_number: Optional[str] = None
    currency: Optional[str] = Field(default="BDT", min_length=1)
    items: List[Item] = Field(min_length=1)
