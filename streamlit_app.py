"""ChemLab Cloud interface for Streamlit Community Cloud."""

import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from backend import calculators, molecules, reactions, simulations


st.set_page_config(page_title="ChemLab Cloud", page_icon="⚗️", layout="wide")
st.markdown("""<style>
.stApp {background:#f4f7fc;color:#14243e;}
[data-testid="stHeader"] {background:transparent;}
[data-testid="stSidebar"] {background:#fff;border-right:1px solid #dce5f3;}
.block-container {max-width:1250px;padding-top:2.3rem;padding-bottom:3rem;}
h1 {font-size:2.3rem!important;letter-spacing:-.035em;}
h2,h3 {letter-spacing:-.02em;}
[data-testid="stForm"], [data-testid="stMetric"] {
 background:white;border:1px solid #dce5f3;border-radius:18px;padding:24px;
 box-shadow:0 3px 14px #182b4b05;
}
[data-testid="stMetricValue"] {color:#174be0;}
[data-testid="stFormSubmitButton"] button {
 background:#2455e6;color:white;border:0;border-radius:10px;padding:.55rem 1.15rem;
}
[data-testid="stSidebar"] .stRadio [role="radiogroup"] {gap:8px;}
[data-testid="stSidebar"] .stRadio label {
 border-radius:10px;padding:10px 12px;margin:0;
}
[data-testid="stSidebar"] .stRadio label:has(input:checked) {background:#edf2ff;color:#2455e6;}
.brand {font-weight:800;font-size:24px;color:#173b8d;margin:8px 0 0;}
.brand-sub {color:#61718b;font-size:13px;margin-bottom:28px;}
.breadcrumb {color:#667793;font-size:14px;margin-bottom:24px;}
@media(max-width:640px){.block-container{padding:1.2rem;}h1{font-size:1.8rem!important;}}
</style>""", unsafe_allow_html=True)
st.sidebar.markdown('<div class="brand">⚛ ChemLab Cloud</div><div class="brand-sub">Virtual Chemistry Lab</div>', unsafe_allow_html=True)
page = st.sidebar.radio("Workspace", ["Dashboard", "Virtual Lab", "Molecular Explorer", "Chemical Calculator", "Reaction Explorer", "Research Workspace"])
st.sidebar.caption("Session notebook · Download your work to keep it")
st.markdown(f'<div class="breadcrumb">Workspace &nbsp; › &nbsp; {page}</div>', unsafe_allow_html=True)
st.title(page)
st.session_state.setdefault("notebook", [])


def save_record(title, result):
    if st.button("Save to notebook"):
        st.session_state.notebook.append({"title": title, "saved_at": datetime.now(timezone.utc).isoformat(), "result": result})
        st.success("Saved for this session. Download your notebook to keep a copy.")


def number(label, value, minimum=0.0001, maximum=1e12):
    return st.number_input(label, min_value=float(minimum), max_value=float(maximum), value=float(value), format="%.6g")


if page == "Dashboard":
    st.subheader("Explore chemistry, one experiment at a time")
    st.write("Run simulations, inspect molecules and work through chemical calculations.")
    hero = Path(__file__).parent / "public" / "hero-molecule.webp"
    if hero.exists():
        st.image(str(hero), width="stretch")
    for column, label, value in zip(st.columns(3), ["Simulations", "Molecules", "Calculators"], [3, 7, 5]):
        column.metric(label, value)
    st.subheader("Your workspace")
    st.write("Choose a tool from the sidebar. Save experiment results and observations to your research notebook.")
    if st.session_state.notebook:
        st.write(f"{len(st.session_state.notebook)} entries saved in this session.")

elif page == "Virtual Lab":
    kind = st.selectbox("Simulation", list(simulations.TITLES), format_func=simulations.TITLES.get)
    assumptions = {
        "ph": "Strong acid and strong base react 1:1 in an ideal solution at 25 °C. Volumes are additive.",
        "dilution": "Dilution conserves the amount of solute. Final volume must be at least the starting volume.",
        "rate": "An irreversible first-order reaction follows C = C₀ exp(−kt).",
    }
    st.caption(assumptions[kind])
    with st.form("simulation"):
        st.subheader(simulations.TITLES[kind])
        if kind == "ph":
            left, right = st.columns(2)
            with left:
                acid = number("Acid concentration (mol/L)", .1, .0001, 1)
                base = number("Base concentration (mol/L)", .1, .0001, 1)
            with right:
                acid_ml = number("Acid volume (mL)", 25, .1, 1000)
                base_ml = number("Added base volume (mL)", 20, 0, 2000)
            values = dict(acid=acid, acid_ml=acid_ml, base=base, base_ml=base_ml)
        elif kind == "dilution":
            values = dict(initial=number("Initial concentration (mol/L)", .5, .0001, 10), volume=number("Initial volume (mL)", 50, .1, 2000),
                          final=number("Final volume (mL)", 200, .1, 10000))
        else:
            values = dict(initial=number("Initial concentration (mol/L)", 1, .0001, 10), constant=number("Rate constant (s⁻¹)", .1, .000001, 10),
                          time=number("Elapsed time (s)", 10, .01, 86400))
        run = st.form_submit_button("Run experiment")
    if run:
        st.session_state.pop("experiment", None)
        try:
            st.session_state.experiment = {"kind": kind, "values": values, "result": simulations.run(kind, values)}
        except ValueError as error:
            st.error(str(error))
    experiment = st.session_state.get("experiment")
    if experiment and experiment["kind"] == kind and experiment["values"] == values:
        result = experiment["result"]
        for column, metric in zip(st.columns(3), result["metrics"]):
            column.metric(metric["label"], f"{metric['value']} {metric['unit']}")
        chart = result["chart"]
        st.line_chart(pd.DataFrame(chart["points"]), x="x", y="y", x_label=chart["x_label"], y_label=chart["y_label"])
        st.write(result["interpretation"])
        save_record(result["title"], result)

elif page == "Chemical Calculator":
    names = {"mass": "Molar mass", "composition": "Mass percent composition", "molarity": "Molarity", "dilution": "Dilution", "moles": "Amount in moles"}
    kind = st.selectbox("Calculator", list(names), format_func=names.get)
    with st.form("calculator"):
        if kind in {"mass", "composition"}:
            values = dict(formula=st.text_input("Chemical formula", "H2O"))
        elif kind == "molarity":
            values = dict(moles=number("Amount (mol)", .25), volume=number("Solution volume (L)", .5))
        elif kind == "moles":
            values = dict(mass=number("Sample mass (g)", 36.03), molar_mass=number("Molar mass (g/mol)", 18.015))
        else:
            values = dict(initial=number("Initial concentration (mol/L)", .5), volume=number("Initial volume (mL)", 50), final=number("Final volume (mL)", 200))
        run = st.form_submit_button("Calculate")
    if run:
        try:
            result = calculators.calculate(kind, values)
            st.metric(result["label"], f"{result['value']} {result['unit']}")
            for step in result["steps"]:
                st.write(step)
            if "rows" in result:
                st.dataframe(result["rows"], hide_index=True)
        except ValueError as error:
            st.error(str(error))

elif page == "Molecular Explorer":
    slug = st.selectbox("Molecule", list(molecules.CATALOG), format_func=lambda key: molecules.CATALOG[key][0])
    detail = molecules.molecule_detail(slug)
    st.subheader(detail["name"])
    st.write(detail["description"])
    st.write(f"Formula {detail['formula']} · Molar mass {detail['weight']} g/mol · {detail['atoms']} atoms · {detail['bonds']} bonds")
    st.image(detail["svg"]["light"], width=450)
    if detail["structure"]:
        structure = json.dumps(detail["structure"]).replace("<", "\\u003c")
        components.html('''<script src="https://3Dmol.org/build/3Dmol-min.js"></script>
<div id="viewer" style="height:360px;width:100%;position:relative"></div>
<script>const v=$3Dmol.createViewer('viewer',{backgroundColor:'white'});
v.addModel(''' + structure + ''','mol');v.setStyle({},{stick:{},sphere:{scale:0.25}});v.zoomTo();v.render();</script>''', height=370)
        st.caption(detail.get("structure_source", "Representative conformer"))
    st.write("Functional groups", ", ".join(detail["groups"]) or "No listed motifs")
    save_record(detail["name"], {k: detail[k] for k in ("name", "formula", "weight", "atoms", "bonds", "groups")})

elif page == "Reaction Explorer":
    with st.form("reaction"):
        equation = st.text_input("Equation", "H2 + O2 -> H2O")
        run = st.form_submit_button("Balance equation")
    if run:
        try:
            result = reactions.balance(equation)
            def side(terms):
                return " + ".join(f"{term['coefficient']} {term['formula']}" for term in terms)
            st.subheader(side(result["reactants"]) + " → " + side(result["products"]))
            st.write(result["explanation"])
            st.dataframe(result["elements"], hide_index=True)
        except ValueError as error:
            st.error(str(error))

else:
    st.caption("Your notebook is private to this active session. Download a copy before closing or refreshing the app.")
    with st.form("note"):
        title = st.text_input("Note title")
        notes = st.text_area("Observations")
        if st.form_submit_button("Save note"):
            if title.strip() and notes.strip():
                st.session_state.notebook.append({"title": title.strip(), "saved_at": datetime.now(timezone.utc).isoformat(), "result": {"notes": notes.strip()}})
            else:
                st.error("Enter a title and observations.")
    st.download_button("Download notebook", json.dumps(st.session_state.notebook, indent=2, ensure_ascii=False), "chemlab-notebook.json", "application/json")
    for index, record in enumerate(st.session_state.notebook):
        with st.expander(record["title"]):
            st.json(record)
            if st.button("Delete entry", key=f"delete-{index}"):
                st.session_state.notebook.pop(index)
                st.rerun()
