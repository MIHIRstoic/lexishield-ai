from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.contracts import Clause, Contract, Risk


def get_contract(db: Session, contract_id: int) -> Contract | None:
    return db.get(Contract, contract_id)


def get_contract_with_report(db: Session, contract_id: int) -> Contract | None:
    statement = (
        select(Contract)
        .options(selectinload(Contract.clauses).selectinload(Clause.risks))
        .where(Contract.id == contract_id)
    )
    return db.scalar(statement)


def list_contracts(db: Session, skip: int, limit: int) -> list[Contract]:
    statement = (
        select(Contract)
        .options(selectinload(Contract.clauses).selectinload(Clause.risks))
        .order_by(Contract.id)
        .offset(skip)
        .limit(limit)
    )
    return list(db.scalars(statement).unique())


def create_contract(db: Session, contract: Contract) -> Contract:
    db.add(contract)
    db.commit()
    db.refresh(contract)
    return contract


def update_contract(db: Session, contract: Contract, values: dict) -> Contract:
    for key, value in values.items():
        setattr(contract, key, value)
    db.commit()
    db.refresh(contract)
    return contract


def delete_contract(db: Session, contract: Contract) -> None:
    db.delete(contract)
    db.commit()


def create_clause(db: Session, clause: Clause) -> Clause:
    db.add(clause)
    db.commit()
    db.refresh(clause)
    return clause


def get_clause(db: Session, clause_id: int) -> Clause | None:
    return db.get(Clause, clause_id)


def get_clause_with_risks(db: Session, clause_id: int) -> Clause | None:
    statement = (
        select(Clause)
        .options(selectinload(Clause.risks))
        .where(Clause.id == clause_id)
    )
    return db.scalar(statement)


def list_clauses(db: Session, contract_id: int) -> list[Clause]:
    statement = (
        select(Clause)
        .options(selectinload(Clause.risks))
        .where(Clause.contract_id == contract_id)
        .order_by(Clause.id)
    )
    return list(db.scalars(statement).unique())


def delete_clause(db: Session, clause: Clause) -> None:
    db.delete(clause)
    db.commit()


def create_risk(db: Session, risk: Risk) -> Risk:
    db.add(risk)
    db.commit()
    db.refresh(risk)
    return risk


def get_risk(db: Session, risk_id: int) -> Risk | None:
    return db.get(Risk, risk_id)


def list_risks_for_clause(db: Session, clause_id: int) -> list[Risk]:
    statement = select(Risk).where(Risk.clause_id == clause_id).order_by(Risk.id)
    return list(db.scalars(statement))


def list_risks_for_contract(db: Session, contract_id: int) -> list[Risk]:
    statement = (
        select(Risk)
        .join(Clause, Risk.clause_id == Clause.id)
        .where(Clause.contract_id == contract_id)
        .order_by(Risk.id)
    )
    return list(db.scalars(statement))


def delete_risk(db: Session, risk: Risk) -> None:
    db.delete(risk)
    db.commit()
