from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class RiskItemSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    risk_type: str | None = None
    risk_level: str | None = None
    evidence: str | None = None
    reason: str | None = None
    recommendation: str | None = None


class CategorySchema(BaseModel):
    key: str
    label: str
    level: str


class ClauseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    clause_number: str | None = None
    clause_type: str | None = None
    heading: str | None = None
    text: str
    page_number: int | None = None
    confidence: float | None = None
    risk_score: float | None = None
    risk_level: str | None = None
    risks: list[RiskItemSchema] = []


class ContractSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    contract_type: str | None = None
    domain: str | None = None
    domain_confidence: float | None = None
    page_count: int | None = None
    upload_date: datetime
    status: str
    overall_score: float | None = None
    classifier_used: str | None = None
    clauses: list[ClauseSchema] = []


class DocumentSchema(BaseModel):
    filename: str
    page_count: int
    char_count: int
    total_clauses: int


class AcceptedAnalysisSchema(BaseModel):
    status: Literal["Accepted"]
    document: DocumentSchema
    domain: dict
    contract_type: dict
    summary: dict
    clauses: list[dict]
    meta: dict


class RejectedAnalysisSchema(BaseModel):
    status: Literal["Rejected"]
    domain: str
    domain_confidence: float
    reason: str
