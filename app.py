import streamlit as st
import streamlit as st
import json, os
from datetime import date, timedelta
import pandas as pd

st.set_page_config(page_title="Burnout Lab", page_icon="🔥", layout="wide")

st.markdown("""
<style>
.block-container { padding-top: 2rem; padding-bottom: 2rem; max-width: 1150px; }
.stApp { background: linear-gradient(135deg, #0a0e23, #1a1f3a); color: #e0e0e0; }
.stButton>button { background: linear-gradient(135deg, #6e45e2, #89d3ff); border-radius: 12px; font-weight: bold; color: white; border: none; padding: 0.5rem 1.25rem; }
.diagnostic-card { background: linear-gradient(135deg, #6e45e2, #89d3ff); border-radius: 12px; padding: 20px; text-align: center; color: white; margin: 20px 0; box-shadow: 0 8px 24px rgba(0,0,0,0.25); }
.tracking-method { background: rgba(20, 30, 50, 0.5); border-radius: 12px; padding: 18px; margin-bottom: 15px; border: 1px solid rgba(137, 211, 255, 0.2); height: 100%; }
.method-title { color: #89d3ff; font-weight: bold; margin-bottom: 8px; }
.brand-header { display: flex; align-items: center; gap: 12px; background: rgba(20, 30, 50, 0.65); padding: 10px 18px; border-radius: 12px; border: 1px solid rgba(137, 211, 255, 0.25); margin-bottom: 18px; width: fit-content; }
.brand-logo { font-size: 32px; line-height: 1; }
.brand-title { font-size: 20px; font-weight: 800; color: #89d3ff; margin: 0; line-height: 1.1; }
.brand-motto { font-size: 12px; color: #b8c4e0; margin: 2px 0 0 0; font-style: italic; }
.sidebar-title { font-size: 28px; font-weight: 800; color: #89d3ff; margin-bottom: 12px; line-height: 1.2; }
[data-testid="stVerticalBlockBorderWrapper"] { background: rgba(20, 30, 50, 0.45); border-color: rgba(137, 211, 255, 0.2) !important; border-radius: 12px; }
</style>
""", unsafe_allow_html=True)

FILES = {"history": "burnout_history.json", "planner": "planner_data.json", "recovery": "recovery_data.json"}

def load_data():
    out = {}
    for k, path in FILES.items():
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f: out[k] = json.load(f)
            except Exception: out[k] = {}
        else: out[k] = {}
    return out

def save_data(data):
    for k, path in FILES.items():
        with open(path, "w", encoding="utf-8") as f: json.dump(data[k], f, indent=4)

if "data" not in st.session_state: st.session_state.data = load_data()

def render_header():
    st.markdown('<div class="brand-header"><div class="brand-logo">🔥⚡</div><div><div class="brand-title">BURNOUT LAB</div><div class="brand-motto">Measure the strain. Master the recovery.</div></div></div>', unsafe_allow_html=True)

def calculate_flexible_score(method, desc, emoji, rating, act_type, is_weekend=False):
    if method == "I am too foggy / tired to remember": return 7, False
    if method == "Face Scale": return {"😀": 2, "😐": 5, "😫": 8, "💀": 10}.get(emoji, 5), False
    if method == "Rate out of 10": return int(rating), False
    clean = desc.lower().strip()
    if not clean: return 0, True
    drain = {
        "school": {"test": 3, "exam": 4, "homework": 2, "study": 1, "stress": 3, "project": 2},
        "sports": {"competition": 4, "training": 2, "sore": 2, "injury": 3, "match": 3},
        "recovery": {"sleep": -2, "rest": -3, "hydration": -1, "relax": -2}
    }.get(act_type, {})
    score, matched = 0, False
    for w, pts in drain.items():
        if w in clean: score, matched = score + pts, True
    for w in ["fun", "enjoyed", "good", "great", "flow"]:
        if w in clean: score, matched = max(0, score - 2), True
    if len(clean) > 80: score += 1
    vague = not matched
    if vague: score = (3 if len(clean) < 25 else 2) + (2 if "..." in desc or "!!!" in desc else 0)
    if is_weekend and act_type != "recovery": score = max(0, score - 1)
    return max(0, min(score, 10)), vague

def get_diagnostic_level(score):
    if score <= 20: return ("System Nominal 🧊", "Your energy levels are optimal. Maintain balance.")
    if score <= 40: return ("Mild Load 🔋", "Slight fatigue detected. Take structured breaks.")
    if score <= 60: return ("High Load 🧠", "Significant fatigue detected. Reduce workload and take a restorative break.")
    if score <= 80: return ("Very High Strain ⚠️", "Prioritise recovery immediately. Review your schedule.")
    return ("Critical Load 🔥", "Severe strain detected. Reduce workload ASAP and seek support.")

def render_daily_planner():
    st.title("📅 Daily Planner")
    col_date, _ = st.columns([1, 2])
    with col_date: d_key = st.date_input("Select Date", date.today(), key="p_date").strftime("%Y-%m-%d")
    pdata = st.session_state.data["planner"].get(d_key, {"school": False, "sports": False, "recovery": False, "notes": ""})
    with st.form("planner_form"):
        c1, c2, c3 = st.columns(3)
        school = c1.checkbox("📚 School / Study scheduled", value=pdata.get("school", False))
        sports = c2.checkbox("🥋 Training scheduled", value=pdata.get("sports", False))
        rec = c3.checkbox("🛌 Recovery time scheduled", value=pdata.get("recovery", False))
        st.divider()
        notes = st.text_area("Daily Plan Notes", value=pdata.get("notes", ""), height=120)
        if st.form_submit_button("💾 Save Plan"):
            st.session_state.data["planner"][d_key] = {"school": school, "sports": sports, "recovery": rec, "notes": notes}
            save_data(st.session_state.data)
            st.success(f"Plan saved for {d_key}!")

def render_burnout_checkin():
    st.title("🔥 Burnout Check-In")
    top_c1, top_c2 = st.columns([1, 2])
    with top_c1: chosen = st.date_input("Log Date", date.today(), key="c_date")
    with top_c2: method = st.selectbox("Logging Method", ["Describe my day", "Face Scale", "Rate out of 10", "I am too foggy / tired to remember"])
    d_key, wknd = chosen.strftime("%Y-%m-%d"), chosen.weekday() >= 5
    st.write("")
    cols, inputs = st.columns(3), {}
    for col, (label, key) in zip(cols, [("📚 School", "school"), ("🥋 Sports", "sports"), ("🛌 Recovery", "recovery")]):
        with col:
            with st.container(border=True):
                st.subheader(label)
                desc = st.text_input("Notes", key=f"{key}_d") if method == "Describe my day" else ""
                face = st.selectbox("Mood", ["😀", "😐", "😫", "💀"], key=f"{key}_f") if method == "Face Scale" else "😐"
                rate = st.slider("Strain (0-10)", 0, 10, 5, key=f"{key}_r") if method == "Rate out of 10" else 5
                inputs[key] = (desc, face, rate)
    st.write("")
    with st.container(border=True):
        st.subheader("✅ Recovery Checklist")
        habits = ["8+ Hours Sleep", "Hydrated (2L+)", "Screen-Free Break", "Stretching / Mobility"]
        saved_h = st.session_state.data["recovery"].get(d_key, [])
        habit_cols = st.columns(4)
        checked_h = [h for i, h in enumerate(habits) if habit_cols[i].checkbox(h, value=(h in saved_h), key=f"h_{d_key}_{i}")]
    st.write("")
    if st.button("⚡ Calculate Burnout Score", use_container_width=True):
        s_sc, s_v = calculate_flexible_score(method, *inputs["school"], "school", wknd)
        p_sc, p_v = calculate_flexible_score(method, *inputs["sports"], "sports", wknd)
        r_sc, r_v = calculate_flexible_score(method, *inputs["recovery"], "recovery", wknd)
        final = int(max(0, min(100, round(((s_sc + p_sc + r_sc) / 30.0) * 100 - len(checked_h) * 3))))
        title, advice = get_diagnostic_level(final)
        st.session_state.data["history"][d_key] = {"score": final, "school": s_sc, "sports": p_sc, "recovery": r_sc, "level": title}
        st.session_state.data["recovery"][d_key] = checked_h
        save_data(st.session_state.data)
        st.markdown(f'<div class="diagnostic-card"><h2>{title}</h2><h3>Burnout Index: {final} / 100</h3><p>{advice}</p></div>', unsafe_allow_html=True)
        if any([s_v, p_v, r_v]) and method == "Describe my day":
            st.info("Tip: Use keywords like 'exam', 'training', 'sore', or 'sleep' for sharper scoring.")

def render_analytics():
    st.title("📊 Burnout Analytics")
    hist = st.session_state.data.get("history", {})
    if not hist:
        st.info("No check-ins logged yet. Log a day or load sample data on the Tutorial page.")
        return
    df = pd.DataFrame([{"Date": k, **v} for k, v in sorted(hist.items())])
    with st.container(border=True): st.line_chart(df.set_index("Date")["score"])
    with st.container(border=True): st.dataframe(df, use_container_width=True)


def render_tutorial():
    st.title("📖 How to Use Burnout Lab")
    col1, col2 = st.columns([1.2, 1])

    with col1:
        st.markdown(
            '<div class="tracking-method">'
            '<div class="method-title">🚀 4-Step Daily Workflow</div>'
            '<ol>'
            '<li><b>Daily Planner:</b> Tick scheduled School, Training, and Recovery blocks before your day begins.</li>'
            '<li><b>Burnout Check-In:</b> Choose a logging style that fits your energy level (Text, Emoji, 0-10 Slider, or Brain Fog mode).</li>'
            '<li><b>Recovery Checklist:</b> Tick completed recovery habits to subtract 3 points each from your burnout score.</li>'
            '<li><b>Analytics:</b> Watch your trend chart to spot rising fatigue early.</li>'
            '</ol></div>',
            unsafe_allow_html=True
        )

        if st.button("🧪 Load 5-Day Sample Demo Data", use_container_width=True):
            for offset, sc, lvl in [
                (4, 28, "Mild Load 🔋"),
                (3, 45, "High Load 🧠"),
                (2, 72, "Very High Strain ⚠️"),
                (1, 35, "Mild Load 🔋"),
                (0, 18, "System Nominal 🧊")
            ]:
                d = (date.today() - timedelta(days=offset)).strftime("%Y-%m-%d")

                st.session_state.data["history"][d] = {
                    "score": sc,
                    "school": sc // 12,
                    "sports": sc // 15,
                    "recovery": 2,
                    "level": lvl
                }

            save_data(st.session_state.data)
            st.success("Sample data loaded! Open the Analytics tab to view your chart.")

    with col2:
        with st.container(border=True):
            st.table(
                pd.DataFrame(
                    [
                        ("0 - 20", "System Nominal 🧊", "Energy optimal. Maintain balance."),
                        ("21 - 40", "Mild Load 🔋", "Take structured breaks."),
                        ("41 - 60", "High Load 🧠", "Lighten optional workload."),
                        ("61 - 80", "Very High Strain ⚠️", "Prioritise sleep and recovery."),
                        ("81 - 100", "Critical Load 🔥", "Scale back ASAP and seek support.")
                    ],
                    columns=["Score", "Status", "Action"]
                )
            )


# Main application
render_header()

st.sidebar.markdown(""" <style> /* Burnout Lab sidebar branding */ .burnout-brand {     background: linear-gradient(135deg, #151c32 0%, #29245c 55%, #542d70 100%);     padding: 25px 12px;     border-radius: 18px;     text-align: center;     margin: 5px 0 25px 0;     border: 1px solid rgba(180, 140, 255, 0.45);     box-shadow: 0 5px 22px rgba(100, 65, 180, 0.25); }  .burnout-icon {     font-size: 42px;     margin-bottom: 8px; }  .burnout-title {     font-size: 27px;     font-weight: 900;     letter-spacing: 2px;     color: #ffffff;     line-height: 1.2; }  .burnout-subtitle {     font-size: 10px;     letter-spacing: 3px;     color: #c9b8ff;     margin-top: 10px;     font-weight: 700;     text-transform: uppercase; } </style>  <div class="burnout-brand">     <div class="burnout-icon">🔥</div>     <div class="burnout-title">BURNOUT<br>LAB</div>     <div class="burnout-subtitle">PERFORMANCE • RECOVERY • BALANCE</div> </div> """, unsafe_allow_html=True)

page = st.sidebar.radio(
    "Navigation",
    ["Tutorial", "Daily Planner", "Burnout Check-In", "Analytics"],
    label_visibility="collapsed"
)

pages = {
    "Tutorial": render_tutorial,
    "Daily Planner": render_daily_planner,
    "Burnout Check-In": render_burnout_checkin,
    "Analytics": render_analytics
}

# Display selected page
pages[page]()
