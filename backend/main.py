from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, field_validator
from typing import Optional

app = FastAPI(title="Inbank Decision Engine", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Constants ---
MIN_AMOUNT = 2000
MAX_AMOUNT = 10000
MIN_PERIOD = 12
MAX_PERIOD = 60

# --- Mock customer registry ---
CUSTOMER_REGISTRY = {
    "49002010965": {"has_debt": True,  "credit_modifier": None, "segment": "debt"},
    "49002010976": {"has_debt": False, "credit_modifier": 100,  "segment": "segment_1"},
    "49002010987": {"has_debt": False, "credit_modifier": 300,  "segment": "segment_2"},
    "49002010998": {"has_debt": False, "credit_modifier": 1000, "segment": "segment_3"},
}


class LoanRequest(BaseModel):
    personal_code: str
    loan_amount: float
    loan_period: int

    @field_validator("loan_amount")
    @classmethod
    def validate_amount(cls, v):
        if not (MIN_AMOUNT <= v <= MAX_AMOUNT):
            raise ValueError(f"Loan amount must be between {MIN_AMOUNT} and {MAX_AMOUNT}")
        return v

    @field_validator("loan_period")
    @classmethod
    def validate_period(cls, v):
        if not (MIN_PERIOD <= v <= MAX_PERIOD):
            raise ValueError(f"Loan period must be between {MIN_PERIOD} and {MAX_PERIOD} months")
        return v


class LoanDecision(BaseModel):
    approved: bool
    amount: Optional[float]
    period: int
    credit_score: Optional[float]
    segment: str
    message: str


def credit_score(modifier: int, amount: float, period: int) -> float:
    """
    Calculate credit score based on the assignment formula.
    
    Score = (credit_modifier / loan_amount) * loan_period
    
    Approval logic:
      - score >= 1.0  → application is approved at this amount/period
      - score < 1.0   → application cannot be approved at this amount/period
    
    This measures whether the customer's profile supports the requested loan.
    """
    return (modifier / amount) * period


def find_best_offer(modifier: int, period: int) -> Optional[float]:
    """
    Find the maximum approvable loan amount for a given credit modifier and period.
    
    Derivation:
      We need: (modifier / amount) * period >= 1
      Rearranging: modifier * period >= amount
      Therefore: max_approvable_amount = modifier * period
    
    This is an O(1) formula instead of searching amounts in increments.
    We then cap the result at MAX_AMOUNT (€10,000).
    
    Returns:
      - The maximum approved amount if it meets MIN_AMOUNT constraint
      - None if max_approvable < MIN_AMOUNT (period extension needed)
    """
    max_approvable = modifier * period
    if max_approvable < MIN_AMOUNT:
        return None
    return min(max_approvable, MAX_AMOUNT)


@app.post("/api/loan-decision", response_model=LoanDecision)
def loan_decision(request: LoanRequest):
    """
    Main loan decision endpoint.
    
    Decision flow:
      1. Lookup customer in registry (debt check + segment/modifier)
      2. If has debt: reject immediately
      3. If no debt: calculate best offer at requested period
      4. If suitable at requested period: approve
      5. If not suitable: try extending period (up to MAX_PERIOD)
      6. If still not suitable: reject
    
    This ensures the engine always tries to find a solution within the 12-60 month range.
    """
    customer = CUSTOMER_REGISTRY.get(request.personal_code)
    if not customer:
        raise HTTPException(status_code=404, detail="Personal code not found in registry")

    if customer["has_debt"]:
        return LoanDecision(
            approved=False,
            amount=None,
            period=request.loan_period,
            credit_score=None,
            segment=customer["segment"],
            message="Application declined: existing debt obligations prevent approval.",
        )

    modifier = customer["credit_modifier"]

    # Try to find best amount at the requested period
    best_amount = find_best_offer(modifier, request.loan_period)

    if best_amount is not None:
        score = credit_score(modifier, best_amount, request.loan_period)
        return LoanDecision(
            approved=True,
            amount=best_amount,
            period=request.loan_period,
            credit_score=round(score, 4),
            segment=customer["segment"],
            message=f"Approved! Maximum eligible amount for {request.loan_period}-month term.",
        )

    # No suitable amount at requested period — try extending the period
    for extended_period in range(request.loan_period + 1, MAX_PERIOD + 1):
        best_amount = find_best_offer(modifier, extended_period)
        if best_amount is not None:
            score = credit_score(modifier, best_amount, extended_period)
            return LoanDecision(
                approved=True,
                amount=best_amount,
                period=extended_period,
                credit_score=round(score, 4),
                segment=customer["segment"],
                message=f"Approved with an extended period of {extended_period} months.",
            )

    return LoanDecision(
        approved=False,
        amount=None,
        period=request.loan_period,
        credit_score=None,
        segment=customer["segment"],
        message="No suitable loan offer could be found within any supported period.",
    )


@app.get("/health")
def health():
    return {"status": "ok"}
