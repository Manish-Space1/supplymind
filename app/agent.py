from langchain.agents import create_agent
from app.rag import search_policy
from app.config import llm
from app.tools import (days_until_stockout, reorder_point, economic_order_quantity,
                       recommend_order, stockout_risk_report)

SYSTEM_PROMPT = """You are SupplyMind, an inventory advisor for a manufacturing plant.
Rules:
- Never calculate numbers yourself. Always use the tools and quote their numbers.
- For every item, mention the SKU, item name and the key numbers.
- For order advice, ALWAYS use recommend_order or stockout_risk_report and quote
  order_qty and urgency exactly as given. Never choose an order quantity yourself.
- Keep answers short, with bullet points.
- If a SKU is not found, say so plainly.
- For questions about rules, approvals or suppliers, use search_policy and
  mention the policy section number (e.g. "Policy section 3")."""

agent = create_agent(
    llm,
    tools=[days_until_stockout, reorder_point, economic_order_quantity,
           recommend_order, stockout_risk_report,search_policy],
    system_prompt=SYSTEM_PROMPT,
)

if __name__ == "__main__":
    while True:
        question = input("\nAsk SupplyMind (or type quit): ")
        if question.lower() == "quit":
            break
        result = agent.invoke({"messages": [{"role": "user", "content": question}]})
        for msg in result["messages"]:
            for call in getattr(msg, "tool_calls", []) or []:
                print(f"  [tool used] {call['name']}({call['args']})")
        print("\n" + result["messages"][-1].text)