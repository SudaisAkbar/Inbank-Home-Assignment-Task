# Inbank Loan Decision Engine

A take-home assignment implementing a loan decision engine with a FastAPI backend and a vanilla HTML/JS frontend.

---

## Project Structure

```
inbank-decision-engine/
├── backend/
│   ├── main.py            # FastAPI application — single endpoint + business logic
│   ├── test_main.py       # Pytest test suite
│   └── requirements.txt
└── frontend/
    └── index.html         # Single-file frontend (no build step required)
```

---

## Running Locally

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

API is now available at `http://localhost:8000`.  
Interactive docs: `http://localhost:8000/docs`

### Frontend

Simply open `frontend/index.html` in your browser.  
(No build step, no `npm install`, just a file.)

---

## API

### `POST /api/loan-decision`

**Request body**
```json
{
  "personal_code": "49002010987",
  "loan_amount": 4000,
  "loan_period": 24
}
```

**Response**
```json
{
  "approved": true,
  "amount": 7200.0,
  "period": 24,
  "credit_score": 1.0,
  "segment": "segment_2",
  "message": "Approved! Maximum eligible amount for 24-month term."
}
```

**Constraints (validated server-side)**
| Field | Min | Max |
|---|---|---|
| `loan_amount` | 2 000 € | 10 000 € |
| `loan_period` | 12 months | 60 months |

---

## Test Personal Codes

| Code | Behaviour |
|---|---|
| `49002010965` | Has existing debt → always declined |
| `49002010976` | Segment 1 — credit modifier **100** |
| `49002010987` | Segment 2 — credit modifier **300** |
| `49002010998` | Segment 3 — credit modifier **1000** |

---

## Scoring Algorithm

```
credit_score = (credit_modifier / loan_amount) * loan_period

credit_score >= 1  →  approved
credit_score <  1  →  not approved at this amount/period
```

**Maximum approved amount** for a given period is derived directly:

```
max_amount = min(credit_modifier × loan_period, 10 000)
```

If `max_amount < 2 000`, the engine extends the loan period (by 1 month at a time, up to 60) until a valid offer is found. If none exists, the application is declined.

---

## Running Tests

```bash
cd backend
pytest test_main.py -v
```

Test cases cover:
- Debt scenario (always declined)
- Segment 1 — low modifier, period extension triggered
- Segment 2 — mid modifier, standard approval and max cap
- Segment 3 — high modifier, always hits 10 000 €
- Input validation (out-of-range amounts and periods)
- Unknown personal code (404)
- Health check

---

## Design Decisions

### Why FastAPI?
FastAPI gives automatic OpenAPI docs (`/docs`), Pydantic validation at the boundary (so the business logic never sees invalid data), and is fast to iterate on. For a small decision engine this is a natural fit.

### Why is `find_best_offer` a formula, not a loop?
`credit_score >= 1  ↔  modifier × period >= amount`.  
So the maximum approvable amount is simply `modifier × period`, capped at `MAX_AMOUNT`. This is O(1) instead of scanning amounts in steps — simpler, faster, and exact.

### Period extension strategy
The spec says "if no suitable amount is found within the selected period, try to find a new suitable period." The implementation increments the period by 1 month, finds the best amount for each, and returns the first valid offer. This ensures the shortest possible term extension is recommended to the customer.

### Frontend: vanilla HTML, no framework
The frontend is a single `index.html` — no `npm`, no bundler, no node_modules. It communicates with the backend via `fetch`. For a demo/take-home this is the fastest path to a working UI reviewers can open with one double-click. A production app would use React/Next.js.

---

## Question: What would I improve about the assignment?

**I would make the scoring algorithm more realistic by introducing risk tiers.**

The current algorithm (`(modifier / amount) * period >= 1`) is intentionally primitive, but it creates a counter-intuitive result: the engine always recommends the *maximum* possible amount for the longest period, even when the customer asked for less. In real lending, a responsible recommendation considers the customer's affordability (debt-to-income ratio, monthly payment size) not just the credit modifier.

I would improve the assignment by asking candidates to implement a **monthly payment constraint** alongside the credit score:

```
monthly_payment = amount / period
max_monthly     = credit_modifier × some_factor
approved        = credit_score >= 1 AND monthly_payment <= max_monthly
```

This forces candidates to think about *two* competing axes (total amount vs. monthly burden), makes the search space genuinely two-dimensional, and produces recommendations that feel more financially meaningful.
