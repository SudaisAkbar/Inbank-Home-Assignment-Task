# Inbank Decision Engine

This is my solution for the Inbank loan decision engine assignment.

---

## Project Structure

```
inbank-decision-engine/
├── backend/
│   ├── main.py            # FastAPI app with the single endpoint + all business logic
│   ├── test_main.py       # All the pytest tests
│   └── requirements.txt
└── frontend/
    └── index.html         # Simple single-file frontend (no build tools needed)
```

---

## How to Run Locally

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

The API will be running at `http://localhost:8000`.

### Frontend

Just open `frontend/index.html` in your browser. That's it — no npm, no build step, nothing.

---

## API Endpoint

### `POST /api/loan-decision`

**Request example:**

```json
{
  "personal_code": "49002010987",
  "loan_amount": 4000,
  "loan_period": 24
}
```

**Response example:**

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

---

## Constraints

- `loan_amount`: 2 000 € – 10 000 €
- `loan_period`: 12 – 60 months

All validation is done on the backend with Pydantic.

---

## Test Personal Codes

| Personal Code | Behaviour |
|---|---|
| `49002010965` | Has debt → always declined |
| `49002010976` | Segment 1 (modifier 100) |
| `49002010987` | Segment 2 (modifier 300) |
| `49002010998` | Segment 3 (modifier 1000) |

---

## Scoring Logic

```
credit_score = (credit_modifier / loan_amount) * loan_period

if credit_score >= 1       → approved
if credit_score < 1        → not approved at this amount/period
```

**Maximum approved amount** = `min(credit_modifier * loan_period, 10_000)`

If the requested amount can't be approved for the chosen period, the engine tries extending the period month by month (up to 60) until it finds a valid offer. If nothing works, the application is declined.

---

## Running the Tests

```bash
cd backend
pytest test_main.py -v
```

The tests cover:

- Debt rejection
- Period extension logic (Segment 1)
- Normal approvals + max amount capping
- Input validation
- Unknown personal code handling
- Health check

---

## Design Decisions & Thoughts

I went with **FastAPI** because it's perfect for this kind of small service — great validation, automatic docs at `/docs`, and super quick to work with.

The **`find_best_offer` function** is just pure math instead of loops because the condition `credit_score >= 1` can be rearranged to `max_amount = modifier * period`. It's cleaner, faster, and exact.

For the **period extension**, I increment by 1 month at a time and return the shortest possible extension. I think that's the most customer-friendly approach.

The **frontend** is deliberately just one `index.html` file with plain JavaScript + fetch. For a take-home task it felt like the right choice — anyone can open it instantly with a double-click.

---

## What I Would Improve

If this were a real production feature, I'd make the scoring algorithm more realistic.

The current formula always pushes the maximum possible amount, even if the customer asked for much less. In real life, you also need to consider affordability — especially the **monthly payment burden**.

I would add a **monthly payment check** on top of the credit score. Something like:

```
monthly_payment = amount / period
max_affordable_monthly = credit_modifier * some_factor

approved = (credit_score >= 1) and (monthly_payment <= max_affordable_monthly)
```

That would create a proper two-dimensional decision space and lead to much more sensible, responsible recommendations.
