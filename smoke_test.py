import streamlit as st

st.set_page_config(page_title="CORBEL-STM Hosting Test")
st.title("CORBEL-STM Hosting Test")
st.success("Streamlit is working.")
st.write("Streamlit version:", st.__version__)
print("[CORBEL SMOKE TEST] Streamlit script executed.", flush=True)
