import pandas as pd
import streamlit as st
from app.agent import agent
from app.tools import inventory, stockout_risk_report

st.set_page_config(page_title="SupplyMind", page_icon="📦", layout="wide")


@st.cache_data(ttl=600)
def load_report() -> pd.DataFrame:
    df = pd.DataFrame(stockout_risk_report.invoke({}))
    df = df.merge(inventory[["sku", "supplier", "unit_cost"]], on="sku")
    df["order_value"] = df["order_qty"] * df["unit_cost"]
    df["level"] = df["urgency"].str.split(":").str[0]
    return df


COLORS = {"EXPEDITE": "#7F1D1D", "ORDER TODAY": "#78350F", "ORDER SOON": "#713F12"}

def color_level(val):
    return f"background-color: {COLORS.get(val, '')}"


report = load_report()

# ---------- Header + KPI cards ----------
st.title("📦 SupplyMind")
st.caption("AI inventory & procurement advisor · numbers from tested tools · rules from company policy")

c1, c2, c3, c4 = st.columns(4)
c1.metric("SKUs tracked", len(inventory))
c2.metric("🔴 Expedite now", int((report["level"] == "EXPEDITE").sum()))
c3.metric("🟠 Order today / soon", int(report["level"].isin(["ORDER TODAY", "ORDER SOON"]).sum()))
c4.metric("💰 Recommended spend", f"₹{report['order_value'].sum() / 1e5:.1f} lakh")

# ---------- Sidebar: one-click questions ----------
with st.sidebar:
    st.header("Try asking")
    examples = [
        "Which items are at risk of stock-out?",
        "What should I do about SKU-020?",
        "Who must approve a Rs 1,50,000 order?",
        "SKU-020 is critical. What should I order and what does policy say?",
    ]
    for q in examples:
        if st.button(q, use_container_width=True):
            st.session_state.pending = q
    st.divider()
    if st.button("🗑️ Clear chat", use_container_width=True):
        st.session_state.messages = []
    st.caption("Built with LangChain · Gemini · Chroma · Streamlit")

tab_chat, tab_risk, tab_policy = st.tabs(["💬 Ask SupplyMind", "📊 Risk dashboard", "📄 Policy"])

# ---------- Tab 1: chat ----------
# ---------- Tab 1: chat ----------
with tab_chat:
    if "messages" not in st.session_state:
        st.session_state.messages = []
    history = st.container()          # a reserved space ABOVE the input box
    question = st.chat_input("Ask about stock, orders or policy") or st.session_state.pop("pending", None)

    with history:
        for m in st.session_state.messages:
            st.chat_message(m["role"]).markdown(m["content"])
        if question:
            st.chat_message("user").markdown(question)
            st.session_state.messages.append({"role": "user", "content": question})
            with st.chat_message("assistant"):
                with st.spinner("Checking inventory and policy..."):
                    result = agent.invoke({"messages": st.session_state.messages})
                answer = result["messages"][-1].text
                tools = [c["name"] for msg in result["messages"]
                         for c in (getattr(msg, "tool_calls", None) or [])]
                st.markdown(answer)
                if tools:
                    st.caption("🔧 Tools used: " + ", ".join(dict.fromkeys(tools)))
            st.session_state.messages.append({"role": "assistant", "content": answer})

# ---------- Tab 2: risk dashboard ----------
with tab_risk:
    f1, f2 = st.columns(2)
    levels = f1.multiselect("Urgency", list(COLORS), default=list(COLORS))
    suppliers = f2.multiselect("Supplier", sorted(report["supplier"].unique()))
    view = report[report["level"].isin(levels)]
    if suppliers:
        view = view[view["supplier"].isin(suppliers)]

    st.subheader(f"{len(view)} items need action")
    cols = ["level", "sku", "item", "supplier", "on_hand", "days_left",
            "lead_time_days", "reorder_point", "order_qty", "order_value"]
    st.dataframe(
        view[cols].style.map(color_level, subset=["level"]),
        hide_index=True, use_container_width=True,
        column_config={
            "level": "Urgency", "sku": "SKU", "item": "Item", "supplier": "Supplier",
            "on_hand": "On hand", "days_left": st.column_config.NumberColumn("Days left", format="%.1f"),
            "lead_time_days": "Lead time (d)", "reorder_point": "Reorder point",
            "order_qty": "Order qty", "order_value": st.column_config.NumberColumn("Order value (₹)", format="%d"),
        },
    )

    st.subheader("Days of stock left vs supplier lead time (top 15 most urgent)")
    chart = view.head(15).set_index("sku")[["days_left", "lead_time_days"]]
    st.bar_chart(chart, stack=False, color=["#F59E0B", "#64748B"])
    st.caption("Where the amber bar is shorter than the grey bar, stock runs out before a normal delivery arrives.")

# ---------- Tab 3: policy ----------
with tab_policy:
    with open("data/procurement_policy.md", encoding="utf-8") as f:
        st.markdown(f.read())