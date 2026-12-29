"""CORBEL-STM web UI. Local Windows preview or authenticated cloud client."""
print("[CORBEL] Frontend script started.", flush=True)
import base64
import json
import os
import time
from math import isfinite
import streamlit as st

# Public, read-only infrastructure diagnostic. No design UI or data access.
if st.query_params.get("diagnostic") == "1":
    st.set_page_config(page_title="CORBEL-STM | Connectivity diagnostic")
    st.title("CORBEL-STM — Web connectivity test")
    st.success("The Streamlit browser session is working.")
    st.write(f"Streamlit version: {st.__version__}")
    st.info("This test does not access Google authentication, engineering data, or the Windows MATLAB backend.")
    print("[CORBEL] Connectivity diagnostic rendered.", flush=True)
    st.stop()


st.set_page_config(page_title="CORBEL-STM ACI 318-25",layout="wide")
st.title("CORBEL-STM™ ACI 318-25")
st.caption("Strut and Tie Modeling and Optimization Tools · Developed by ALPS CONSULTANTS · Copyright 2026")
print(f"[CORBEL] Landing rendered; Streamlit {st.__version__}.", flush=True)

# The official Google brand image is served by Google's public brand assets.
def google_sign_in_button(*, disabled=False):
    st.markdown(
        """<style>
        .st-key-google_login button {
            background: #ffffff !important; color: #1f1f1f !important;
            border: 1px solid #747775 !important; border-radius: 6px !important;
            padding: 0 12px !important; min-height: 40px;
            font-family: "Google Sans", Roboto, Arial, sans-serif;
            font-size: 14px; font-weight: 500;
        }
        .st-key-google_login button img {
            width: 18px; height: 18px; object-fit: contain; margin-right: 10px;
        }
        .st-key-google_login button:not(:disabled):hover {
            background: #f7f8f8 !important; border-color: #747775 !important;
        }
        .st-key-google_login button:disabled { opacity: .65; }
        </style>""",
        unsafe_allow_html=True,
    )
    st.button(
        "![Google logo](https://developers.google.com/static/identity/images/g-logo.png) Sign in with Google",
        key="google_login",
        type="secondary",
        on_click=None if disabled else st.login,
        disabled=disabled,
    )

# Local exception is explicitly enabled by the loopback-only Windows launcher.
# The cloud distribution does not contain the MATLAB backend and always requires login.
local = False  # Cloud mode requires Google login unconditionally.
if not local:
    try:
        allowed = st.secrets["access"]["allowed_emails"]
        auth = st.secrets["auth"]
        required = ("redirect_uri", "cookie_secret", "client_id", "client_secret", "server_metadata_url")
        if not isinstance(allowed, (list, tuple)) or not allowed:
            raise ValueError("Invalid allowlist")
        if any(not isinstance(auth.get(k), str) or not auth[k].strip() or auth[k].startswith("REPLACE_") for k in required):
            raise ValueError("Incomplete identity provider configuration")
    except Exception:
        print("[CORBEL] Authentication setup missing or incomplete; access locked.", flush=True)
        st.info("Web frontend is online.")
        google_sign_in_button(disabled=True)
        st.warning("Google authentication is not configured. Contact the administrator. The design interface is locked.")
        st.stop()
    try:
        logged_in = st.user.is_logged_in
    except Exception:
        st.error("Google authentication could not be initialized. Check the Streamlit authentication settings.")
        st.stop()
    if not logged_in:
        google_sign_in_button()
        st.stop()
    identity=st.user.to_dict()
    if (identity.get("iss") not in ("https://accounts.google.com","accounts.google.com")
            or not isinstance(identity.get("exp"),(int,float))
            or identity["exp"] <= time.time()):
        st.warning("Google session expired or invalid. Please sign in again.")
        st.button("Sign out",on_click=st.logout)
        st.stop()
    from common import approved_identity
    if not approved_identity(identity.get("email"),identity.get("email_verified"),allowed):
        st.error("This Google account is not authorized.")
        st.button("Sign out",on_click=st.logout)
        st.stop()
    st.sidebar.caption(identity["email"])
    st.sidebar.button("Sign out",on_click=st.logout)
else:
    st.info("Local Windows preview · no public access")
try:
    import pandas as pd
    from common import DIMENSIONS, FACTORS, REBAR, BAR_SIZES, SA, defaults, default_options, clean_input, clean_options, form_from_result
except ImportError:
    st.error("The design interface could not start because an application dependency is missing. Please contact the administrator.")
    st.stop()
st.warning("Preliminary engineering design aid. Verify calculations, detailing and anchorage independently before construction.")
if "pending_values" in st.session_state:
    pending=st.session_state.pop("pending_values")
    for k,v in pending.items(): st.session_state[k]=v
left,center,right=st.columns([1.05,1.55,1.35])
with left:
    st.subheader("Design inputs")
    base=defaults()
    form={"modelType":st.selectbox("STM model",["SINGLE_CORBEL","DOUBLE_CORBEL"],format_func=lambda v:v.replace("_"," ").title(),key="modelType")}
    for k,(label,default,lo,hi) in DIMENSIONS.items():
        form[k]=st.number_input(label,min_value=lo,max_value=hi,value=default,key=k)
    for n,db,label,val in REBAR:
        disabled=form["modelType"]=="DOUBLE_CORBEL" and n=="nVerticalTie"
        c1,c2=st.columns(2)
        form[n]=c1.number_input(f"{label} quantity ({n})",1,100,4,key=n,disabled=disabled)
        form[db]=c2.selectbox(f"Bar diameter ({db})",BAR_SIZES,index=BAR_SIZES.index(val),key=db,disabled=disabled)
    with st.expander("STM settings"):
        for k,v in FACTORS.items():
            form[k]=st.number_input(k,.01,2.0 if k=="mu" else 1.0,v,step=.01,key=k)
    with st.expander("SA settings"):
        options={}
        for k,(v,lo,hi) in SA.items():
            options[k]=st.number_input(k,lo,hi,v,format="%d" if isinstance(v,int) else "%.6f",key=k)
    valid=True
    try:
        inp=clean_input(form); clean_options(options,inp["cx_mm"])
        st.caption(f"h = {inp['h_mm']:.1f} mm · d = {inp['d_mm']:.1f} mm · cover CG = {inp['cover_to_rebar_cg_mm']:.1f} mm · xmax = {inp['xmax_mm']:.1f} mm")
        if inp["h2_mm"]<.5*inp["h_mm"]: st.warning("h2 is less than 0.5h.")
    except ValueError as exc:
        st.error(str(exc)); valid=False
    c1,c2=st.columns(2)
    run=c1.button("Calculate",type="primary",disabled=not valid,use_container_width=True)
    optimize=c2.button("Optimize SA",disabled=not valid,use_container_width=True)
    st.download_button("Save input JSON",json.dumps({"form":form,"options":options},indent=2),"corbel_input.json")
    uploaded=st.file_uploader("Load input JSON",type=["json"])
    if uploaded is not None and st.button("Load saved input"):
        try:
            if uploaded.size>100000: raise ValueError("Input file too large.")
            saved=json.loads(uploaded.getvalue())
            clean_input(saved["form"]); clean_options(saved["options"],saved["form"]["cx_mm"])
            st.session_state.pending_values={**saved["form"],**saved["options"]}
            st.session_state.pop("output",None); st.rerun()
        except Exception as exc: st.error(f"Invalid saved inputs: {exc}")
if run or optimize:
    st.session_state.pop("output",None)
    mode="optimize" if optimize else "run"
    try:
        with st.status("Running MATLAB R2024a…" if not optimize else "Running simulated annealing…",expanded=False) as status:
            from remote_client import execute
            remote=st.secrets["backend"]
            data=execute(remote["url"],remote["token"],form,options,mode)
            result_form=form_from_result(data["result"]["input"])
            st.session_state.output={"data":data,"form":result_form if optimize and data["optimization"].get("success") else form,"options":options}
            status.update(label="Calculation completed",state="complete")
        if optimize and data["optimization"].get("success"):
            st.session_state.pending_values=result_form
            st.rerun()
    except Exception as exc:
        st.error(f"Calculation failed: {exc}" if local else "Calculation failed. Check backend availability or contact the administrator.")
with center:
    st.subheader("Geometry + STM")
    if "output" not in st.session_state:
        st.info("Set the inputs and select Calculate or Optimize SA.")
if "output" in st.session_state:
    record=st.session_state.output; data=record["data"]; r=data["result"]; o=data["optimization"]
    if record["form"]!=form or record["options"]!=options:
        st.warning("Inputs/settings changed. Displayed results belong to the previous calculation.")
    with center:
        zoom = st.checkbox("Zoom extents",value=False) if "image_zoom_png" in data else False
        selected_image=data["image_zoom_png"] if zoom else data["image_png"]
        st.image(base64.b64decode(selected_image,validate=True))
        if o.get("message"):
            if o.get("success"): st.success(o["message"])
            else: st.error(o["message"]+" Current inputs unchanged.")
            with st.expander("SA iteration log",expanded=True): st.code(o.get("logText",""),language="text")
    with right:
        st.subheader("DCR verification")
        st.metric("Maximum DCR",r["status"]["maxDCR"])
        if r["status"]["isPass"]: st.success("PASS — calculation checks")
        else: st.error("NG — calculation checks")
        if o.get("success"):
            st.metric("SA estimated cost",f"{o['bestCost']:,.2f}")
        def numeric(v): return isinstance(v,(float,int)) and isfinite(v)
        df=pd.DataFrame([(k,v,"PASS" if numeric(v) and v<=1 else "NG" if numeric(v) else "N/A") for k,v in r["DCR"].items()],columns=["Check","DCR","Result"])
        def shade(row):
            v=row["DCR"]
            color="#d7efda" if numeric(v) and v<.6 else "#ffe2b5" if numeric(v) and v<=.9 else "#ffc4c4" if numeric(v) else "#eaeaea"
            return [f"background-color:{color};color:#222"]*len(row)
        st.dataframe(df.style.apply(shade,axis=1).format({"DCR":"{:.3f}"},na_rep="—"),hide_index=True,use_container_width=True)
        st.subheader("Reinforcement")
        st.dataframe(pd.DataFrame(list(r["reinf"].items()),columns=["Item","Value"]),hide_index=True)
        report=r["reportText"]+"\n\n"+o.get("logText","")
        st.download_button("Download TXT report",report,"corbel_report.txt")
        st.download_button("Download STM plot",base64.b64decode(selected_image),"corbel_stm.png")
        with st.expander("Full report"): st.text(report)
