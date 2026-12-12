from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import relationship

from app.core.database import Base


class Contract(Base):
    __tablename__ = "contracts"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, nullable=False)
    contract_type = Column(String, nullable=True)
    domain = Column(String, nullable=True)
    domain_confidence = Column(Float, nullable=True)
    page_count = Column(Integer, nullable=True)
    upload_date = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    status = Column(String, nullable=False, default="uploaded")
    overall_score = Column(Float, nullable=True)
    classifier_used = Column(String, nullable=True)

    clauses = relationship("Clause", back_populates="contract", cascade="all, delete-orphan", passive_deletes=True)


class Clause(Base):
    __tablename__ = "clauses"

    id = Column(Integer, primary_key=True, index=True)
    contract_id = Column(Integer, ForeignKey("contracts.id", ondelete="CASCADE"), nullable=False)
    clause_number = Column(String, nullable=True)
    clause_type = Column(String, nullable=True)
    heading = Column(String, nullable=True)
    text = Column(Text, nullable=False)
    page_number = Column(Integer, nullable=True)
    confidence = Column(Float, nullable=True)
    risk_score = Column(Float, nullable=True)
    risk_level = Column(String, nullable=True)

    contract = relationship("Contract", back_populates="clauses")
    risks = relationship("Risk", back_populates="clause", cascade="all, delete-orphan", passive_deletes=True)


class Rule(Base):
    __tablename__ = "rules"

    id = Column(String, primary_key=True)
    category = Column(String, nullable=False, index=True)
    patterns = Column(JSON, nullable=False)
    condition = Column(Text, nullable=True)
    weight = Column(Float, nullable=False)
    explanation = Column(Text, nullable=False)
    recommendation = Column(Text, nullable=False)


class Risk(Base):
    __tablename__ = "risks"

    id = Column(Integer, primary_key=True, index=True)
    clause_id = Column(Integer, ForeignKey("clauses.id", ondelete="CASCADE"), nullable=False)
    risk_type = Column(String, nullable=True)
    risk_level = Column(String, nullable=True)
    reason = Column(Text, nullable=True)
    evidence = Column(Text, nullable=True)
    recommendation = Column(Text, nullable=True)
    rule_id = Column(String, ForeignKey("rules.id", ondelete="SET NULL"), nullable=True)

    clause = relationship("Clause", back_populates="risks")
