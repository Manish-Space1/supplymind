# 📦 SupplyMind: AI Inventory & Procurement Advisor

An AI agent that answers inventory questions in plain English: which items will run out,
what to order and how urgently, and what company policy says. **Every number comes from
tested Python tools, and every rule comes from the policy document (RAG).** The LLM
never does maths.

![SupplyMind demo](docs/demo.png)

## What it does
- **Stock-out risk:** finds SKUs that will run out before a new delivery could arrive
- **Order advice:** reorder point (95% service level), safety stock, EOQ, and the recommended
  order quantity with urgency (EXPEDITE / ORDER TODAY / ORDER SOON)
- **Policy answers (RAG):** approval limits, emergency orders, preferred suppliers, with section references
- **Combines both:** *"SKU-020 is critical. What should I order and what does policy say?"*

## Example
> **Q:** SKU-020 is critical. What should I order and what does policy say about expediting?
> **A:** Order **482 units** and **EXPEDITE**: at the normal 27-day lead time, stock runs out about
> 26 days before delivery. Policy section 3 allows same-day emergency orders with the Plant
> Manager's verbal approval and expedite charges up to 15% of order value.

## Architecture
```mermaid
flowchart LR
    U[User] --> UI[Streamlit chat UI]
    UI --> A[ReAct agent<br/>LangChain create_agent + Gemini]
    A --> T1[days_until_stockout]
    A --> T2[reorder_point]
    A --> T3[economic_order_quantity]
    A --> T4[recommend_order]
    A --> T5[stockout_risk_report]
    A --> T6[search_policy]
    T1 & T2 & T3 & T4 & T5 --> D[(Inventory + 90 days of sales<br/>pandas)]
    T6 --> V[(Chroma vector DB<br/>Gemini embeddings)]
    V --> P[Procurement policy]
```

## Key design decisions
1. **The LLM never calculates.** Reorder points, EOQ and order quantities are computed in
   tested Python tools; the LLM only chooses tools and explains the results.
2. **Business rules live in code, not prompts.** An early version followed a prompt rule and
   recommended ordering the EOQ (225 units) for SKU-020, which didn't even cover lead-time
   demand (~462). Moving the rule into `recommend_order` fixed it: order max(EOQ, gap to reorder point).
3. **Verified numbers.** Each tool was checked by hand (e.g. SKU-005: 260 ÷ 20.6 = 12.6 days left;
   EOQ = √(2 × 7507 × 500 ÷ 798.8) ≈ 97).
4. **One call for portfolio questions.** `stockout_risk_report` returns ready recommendations
   for all at-risk SKUs instead of the agent making 25 separate calls.

## Supply-chain formulas used
| Metric | Formula |
| --- | --- |
| Days until stock-out | on hand ÷ average daily demand (last 30 days) |
| Safety stock | Z (1.65 for 95%) × σ of daily demand × √lead time |
| Reorder point | average daily demand × lead time + safety stock |
| EOQ | √(2 × annual demand × order cost ÷ holding cost per unit) |

## Tech stack
Python · LangChain (create_agent) · LangGraph · Google Gemini · Chroma · pandas · Streamlit

## Project structure
```
supplymind/
├── app/
│   ├── config.py          # loads API key, sets up the Gemini model
│   ├── generate_data.py   # synthetic inventory (50 SKUs) + 90 days of sales
│   ├── tools.py           # 5 supply-chain tools
│   ├── rag.py             # policy indexing + search_policy tool
│   └── agent.py           # ReAct agent + terminal chat
├── data/                  # inventory.csv, sales.csv, procurement_policy.md
├── docs/demo.png
├── ui.py                  # Streamlit chat app
└── requirements.txt
```

## Run it locally
```bash
git clone https://github.com/Manish-Space1/supplymind.git
cd supplymind
python -m venv .venv
.venv\Scripts\activate            # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env            # then paste your Gemini API key into .env
python app/generate_data.py       # create the sample data
python -m app.rag                 # build the policy index (once)
streamlit run ui.py
```

## Limitations and roadmap
- Data is synthetic; demand uses a simple 30-day average (no seasonality or forecasting)
- Next: LangGraph workflow with a **human-approval step** before drafting a purchase order,
  a critic (reflection) node, an evaluation set of 20 questions, and an MCP server for the tools

## Author
**Manish Ghule**: B.Tech Mechanical Engineering, NIT Tiruchirappalli · BS Data Science, IIT Madras.
Built while learning agentic AI, combining supply-chain internship experience with LLM agents.