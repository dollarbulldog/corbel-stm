"""Form inputs and validation shared by web client and Windows calculation API."""
from math import pi, isfinite
from typing import Mapping

BAR_SIZES = (12, 16, 20, 25, 28, 32)
DIMENSIONS = {
    "Fz_kN": ("Vertical shear (Fz / Vu), kN", 300.0, 0.0, 100000.0),
    "Fx_kN": ("Horizontal tension (Fx / Nu), kN", 50.0, 0.0, 100000.0),
    "a_mm": ("Shear span (av), mm", 250.0, 1.0, 20000.0),
    "lb_mm": ("Bearing length (bl), mm", 150.0, 1.0, 20000.0),
    "bb_mm": ("Bearing width (bb), mm", 250.0, 1.0, 20000.0),
    "b_mm": ("Corbel width (b), mm", 300.0, 1.0, 20000.0),
    "h2_mm": ("Upper height (h2), mm", 320.0, 1.0, 20000.0),
    "h1_mm": ("Lower sloping height (h1), mm", 180.0, 1.0, 20000.0),
    "cx_mm": ("Column projection (cx), mm", 500.0, 1.0, 20000.0),
    "hOutsideBearing_mm": ("Outside bearing depth (hOutside), mm", 250.0, 1.0, 20000.0),
    "nodeWidthInput_mm": ("CCC node width (nodeWidth), mm", 150.0, 1.0, 20000.0),
    "nodeHeightInput_mm": ("CCC node height (nodeHeight), mm", 75.0, 1.0, 20000.0),
    "fc_MPa": ("Concrete strength (fc'), MPa", 28.0, 1.0, 200.0),
    "fy_MPa": ("Steel yield (fy), MPa", 395.0, 1.0, 1500.0),
}
FACTORS = {"mu":1.0,"lambda":1.0,"phiV":.75,"phiB":.65,"phiCorbel":.75,"phiSTM":.75,
           "beta_s_diag":.75,"beta_s_parallel":1.0,"beta_n_CCT":.8,"beta_n_CTT":.6,"beta_n_CCC":1.0}
REBAR = (("nTopTie","dbTopTie_mm","Primary top tie",20),
         ("nHoop","dbHoop_mm","Closed hoop",12),
         ("nVerticalTie","dbVerticalTie_mm","Vertical tie",16))
SA = {"maxIter":(180,1,10000),"targetDCR":(.90,.01,1.0),"T0Factor":(.20,.001,10.0),
      "TminFactor":(.001,.000001,1.0),"geomPerturbFactor":(.18,.001,1.0),"logEvery":(5,1,1000)}
def defaults():
    d = {"modelType":"SINGLE_CORBEL", **{k:v[1] for k,v in DIMENSIONS.items()}, **FACTORS}
    for n,db,_,value in REBAR:
        d[n]=4; d[db]=value
    return d
def default_options():
    return {k:v[0] for k,v in SA.items()}
def number(value, low, high, name, integer=False):
    if type(value) not in (float,int) or not isfinite(value) or not low <= value <= high:
        raise ValueError(f"{name} must be between {low} and {high}.")
    if integer and value != int(value):
        raise ValueError(f"{name} must be an integer.")
    return int(value) if integer else float(value)
def clean_input(raw: Mapping):
    # No caller-supplied derived values or arbitrary MATLAB fields are accepted.
    if not isinstance(raw, Mapping) or set(raw) != set(defaults()):
        raise ValueError("Input keys do not match the CORBEL-STM form schema.")
    out = {}
    if raw["modelType"] not in ("SINGLE_CORBEL","DOUBLE_CORBEL"):
        raise ValueError("Invalid STM model.")
    out["modelType"]=raw["modelType"]
    for k,(_,_,low,high) in DIMENSIONS.items():
        out[k]=number(raw[k],low,high,k)
    for k in FACTORS:
        out[k]=number(raw[k],.01,2.0 if k=="mu" else 1.0,k)
    for n,db,_,_ in REBAR:
        out[n]=number(raw[n],1,100,n,True)
        if type(raw[db]) not in (int,float) or raw[db] not in BAR_SIZES:
            raise ValueError(f"Invalid {db}.")
        out[db]=int(raw[db])
    out["h_mm"]=out["h1_mm"]+out["h2_mm"]
    out["cover_to_rebar_cg_mm"]=40+out["dbTopTie_mm"]/2
    out["d_mm"]=out["h_mm"]-out["cover_to_rebar_cg_mm"]
    if out["d_mm"] <= 0:
        raise ValueError("Effective depth must be positive.")
    out["xmax_mm"]=out["a_mm"]+out["lb_mm"]/2
    out["nHoopPlot"]=out["nHoop"]
    for area,(n,db,_,_) in zip(("AsTop_mm2","Ah_mm2","AsVerticalTie_mm2"),REBAR):
        out[area]=out[n]*pi*out[db]**2/4
    out["Avf_mm2"]=out["AsTieSTM_mm2"]=out["AsTop_mm2"]
    return out
def clean_options(raw, cx):
    if not isinstance(raw, Mapping) or set(raw) != set(SA):
        raise ValueError("SA settings keys do not match the form schema.")
    return {**{k:number(raw[k],lo,hi,k,k in ("maxIter","logEvery"))
               for k,(_,lo,hi) in SA.items()}, "cxFixed_mm":cx}
def form_from_result(inp):
    base = defaults()
    for k in base:
        base[k]=inp[k]
        if k.startswith("n") and k in ("nTopTie","nHoop","nVerticalTie"):
            base[k]=int(base[k])
        elif k in ("dbTopTie_mm","dbHoop_mm","dbVerticalTie_mm"):
            base[k]=int(base[k])
    clean_input(base)
    return base
def approved_identity(email, verified, allowed):
    return (verified is True and isinstance(email,str) and isinstance(allowed,(list,tuple))
            and email.strip().casefold() in {x.strip().casefold() for x in allowed if isinstance(x,str) and x.strip()})


# Compatibility entry point: some Streamlit deployments select common.py.
# When imported by app.py or the Windows API this module remains a pure helper.
if __name__ == "__main__":
    import runpy
    from pathlib import Path
    runpy.run_path(str(Path(__file__).resolve().with_name("app.py")), run_name="__main__")
