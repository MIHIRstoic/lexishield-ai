from app.crud import operations
from app.models.contracts import Clause, Contract, Risk


def _seed_report(db):
    contract = Contract(filename="nested.pdf", status="accepted")
    for number in range(2):
        clause = Clause(
            clause_number=str(number + 1),
            text=f"Clause {number + 1} with sufficient content for a nested report.",
        )
        clause.risks = [
            Risk(
                risk_type=f"Risk {risk_number + 1}",
                risk_level="high",
                evidence="Evidence",
            )
            for risk_number in range(2)
        ]
        contract.clauses.append(clause)
    return operations.create_contract(db, contract)


def test_get_contract_with_report_eagerly_returns_one_two_four(db_session):
    contract = _seed_report(db_session)

    report = operations.get_contract_with_report(db_session, contract.id)

    assert report.filename == "nested.pdf"
    assert len(report.clauses) == 2
    assert sum(len(clause.risks) for clause in report.clauses) == 4


def test_deleting_contract_cascades_through_nested_report(db_session):
    contract = _seed_report(db_session)
    operations.delete_contract(db_session, contract)

    assert db_session.query(Contract).count() == 0
    assert db_session.query(Clause).count() == 0
    assert db_session.query(Risk).count() == 0


def test_contract_pagination_and_update_round_trip(db_session):
    for filename in ("a.pdf", "b.pdf", "c.pdf"):
        operations.create_contract(db_session, Contract(filename=filename))

    page = operations.list_contracts(db_session, skip=1, limit=1)
    updated = operations.update_contract(db_session, page[0], {"status": "reviewed"})

    assert len(page) == 1
    assert page[0].filename == "b.pdf"
    assert updated.status == "reviewed"
    assert len(operations.list_contracts(db_session, skip=0, limit=500)) == 3
