import streamlit as st
from app.agent import agent

st.set_page_config(page_title="SupplyMind", page_icon="📦")
st.title("📦 SupplyMind")
st.caption("AI inventory & procurement advisor: numbers come from tested tools, rules from company policy")

if "messages" not in st.session_state:
    st.session_state.messages = []

with st.sidebar:
    st.subheader("Try asking")
    st.markdown(
        "- Which items are at risk of stock-out?\n"
        "- What should I do about SKU-020?\n"
        "- Who must approve a Rs 1,50,000 order?\n"
        "- SKU-020 is critical. What should I order and what does policy say?"
    )
    if st.button("Clear chat"):
        st.session_state.messages = []
        st.rerun()

for m in st.session_state.messages:
    st.chat_message(m["role"]).markdown(m["content"])

if question := st.chat_input("Ask about stock, orders or policy"):
    st.chat_message("user").markdown(question)
    st.session_state.messages.append({"role": "user", "content": question})

    with st.chat_message("assistant"):
        with st.spinner("Checking inventory and policy..."):
            result = agent.invoke({"messages": st.session_state.messages})
        answer = result["messages"][-1].text
        tools_used = [c["name"] for msg in result["messages"]
                      for c in (getattr(msg, "tool_calls", None) or [])]
        st.markdown(answer)
        if tools_used:
            st.caption("Tools used: " + ", ".join(dict.fromkeys(tools_used)))

    st.session_state.messages.append({"role": "assistant", "content": answer})