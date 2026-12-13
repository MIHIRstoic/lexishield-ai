from alembic import op
import sqlalchemy as sa


revision = "0004_seed_risk_rules"
down_revision = "0003_alignment_scoring"
branch_labels = None
depends_on = None


RULES = [
    {
        "id": "PAY-01",
        "category": "payment",
        "patterns": ["payment due within", r"net \d+", r"within \d+ days"],
        "condition": None,
        "weight": 0.20,
        "explanation": "Payment timing depends on a vague or short period.",
        "recommendation": "Fix a clear due date and payment method.",
    },
    {
        "id": "PAY-02",
        "category": "payment",
        "patterns": ["late payment", "interest at", "per annum"],
        "condition": None,
        "weight": 0.35,
        "explanation": "High late-payment interest increases cost if a payment is delayed.",
        "recommendation": "Cap late-payment interest at a reasonable rate.",
    },
    {
        "id": "PAY-03",
        "category": "payment",
        "patterns": ["may increase", "unilateral", "at its discretion"],
        "condition": None,
        "weight": 0.40,
        "explanation": "Prices can be changed by one party alone.",
        "recommendation": "Require written notice and a cap on increases.",
    },
    {
        "id": "TERM-01",
        "category": "termination",
        "patterns": ["sole discretion", "at any time without cause", "terminate immediately"],
        "condition": None,
        "weight": 0.40,
        "explanation": "One party may end the contract at will.",
        "recommendation": "Ask for mutual termination rights and a notice period.",
    },
    {
        "id": "TERM-02",
        "category": "termination",
        "patterns": ["without cause"],
        "condition": "applies to one party only",
        "weight": 0.35,
        "explanation": "Termination for convenience is one-sided.",
        "recommendation": "Make the right mutual or add compensation.",
    },
    {
        "id": "LIAB-01",
        "category": "liability",
        "patterns": ["unlimited liability", "without limitation", "no limit"],
        "condition": None,
        "weight": 0.60,
        "explanation": "Liability is unlimited, so exposure cannot be predicted.",
        "recommendation": "Negotiate a cap such as the fees paid in the previous 12 months.",
    },
    {
        "id": "LIAB-02",
        "category": "liability",
        "patterns": ["indirect", "consequential", "special damages", "loss of profit"],
        "condition": None,
        "weight": 0.35,
        "explanation": "Indirect and consequential losses are included.",
        "recommendation": "Exclude indirect and consequential damages.",
    },
    {
        "id": "LIAB-03",
        "category": "liability",
        "patterns": ["shall not exceed", "capped at", "maximum liability"],
        "condition": None,
        "weight": 0.10,
        "explanation": "A liability cap is present; check that its level is acceptable.",
        "recommendation": "Confirm the cap covers realistic exposure.",
    },
    {
        "id": "IND-01",
        "category": "indemnity",
        "patterns": ["indemnify", "hold harmless", "defend"],
        "condition": None,
        "weight": 0.45,
        "explanation": "A broad or one-way indemnity may cover claims beyond your control.",
        "recommendation": "Make the indemnity mutual and limited to third-party claims.",
    },
    {
        "id": "CONF-01",
        "category": "confidentiality",
        "patterns": ["perpetual", "indefinitely", "survive termination"],
        "condition": None,
        "weight": 0.30,
        "explanation": "Confidentiality obligations never end.",
        "recommendation": "Limit the term, for example three years after termination.",
    },
    {
        "id": "CONF-02",
        "category": "confidentiality",
        "patterns": ["confidential information means", "including but not limited to"],
        "condition": None,
        "weight": 0.25,
        "explanation": "The definition of confidential information is vague or very wide.",
        "recommendation": "Define the categories of confidential information precisely.",
    },
    {
        "id": "IP-01",
        "category": "intellectual_property",
        "patterns": ["all work product", "assigns all right", "background ip", "moral rights"],
        "condition": None,
        "weight": 0.50,
        "explanation": "All intellectual property, including background IP, is assigned away.",
        "recommendation": "Retain background IP and grant only a licence to the deliverables.",
    },
    {
        "id": "REN-01",
        "category": "renewal",
        "patterns": ["automatically renew", "auto-renew"],
        "condition": None,
        "weight": 0.30,
        "explanation": "The contract renews unless notice is given in time.",
        "recommendation": "Add a calendar reminder; negotiate a shorter notice period.",
    },
    {
        "id": "REN-02",
        "category": "renewal",
        "patterns": [r"(\d{2,3})\s*days notice", r"ninety \(90\) days"],
        "condition": None,
        "weight": 0.25,
        "explanation": "The non-renewal notice period is long.",
        "recommendation": "Reduce the notice period to 30 days.",
    },
    {
        "id": "DISP-01",
        "category": "dispute_resolution",
        "patterns": ["exclusive jurisdiction", "courts of", "arbitration in"],
        "condition": None,
        "weight": 0.35,
        "explanation": "Disputes must be heard in a venue chosen by the other party.",
        "recommendation": "Use a neutral venue or your own jurisdiction.",
    },
    {
        "id": "NC-01",
        "category": "non_compete",
        "patterns": ["non-compete", "shall not compete", "exclusivity", "solicit"],
        "condition": None,
        "weight": 0.45,
        "explanation": "The restriction may limit your business after the contract ends.",
        "recommendation": "Narrow the scope, territory and duration.",
    },
]


def upgrade() -> None:
    rules_table = sa.table(
        "rules",
        sa.column("id", sa.String()),
        sa.column("category", sa.String()),
        sa.column("patterns", sa.JSON()),
        sa.column("condition", sa.Text()),
        sa.column("weight", sa.Float()),
        sa.column("explanation", sa.Text()),
        sa.column("recommendation", sa.Text()),
    )
    existing_ids = set(op.get_bind().execute(sa.select(rules_table.c.id)).scalars())
    missing_rules = [rule for rule in RULES if rule["id"] not in existing_ids]
    if missing_rules:
        op.bulk_insert(rules_table, missing_rules)


def downgrade() -> None:
    pass
