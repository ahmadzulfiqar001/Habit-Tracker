import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta, date
import database as db

# --- Configuration & Styling ---
st.set_page_config(
    page_title="Helix: AI Habit Tracker",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Database Initialization ---
if "db_initialized" not in st.session_state:
    db.init_db()
    db.migrate_json_data()
    st.session_state["db_initialized"] = True

# --- Caching (REMOVED for Instant Updates) ---
# @st.cache_data(ttl=60) -- removed to allow instant interaction updates
def get_analytics_data(start, end):
    return db.get_logs(start, end)


# HELIX DESIGN SYSTEM (Neumorphism + Glassmorphism)
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&display=swap');

    :root {
        --bg-main: #09090b;
        --glass-panel: rgba(24, 24, 27, 0.4);
        --glass-border: rgba(255, 255, 255, 0.08);
        --accent-primary: #10b981;
        --accent-glow: rgba(16, 185, 129, 0.3);
        --text-primary: #fafafa;
        --text-secondary: #a1a1aa;
    }

    /* Global App Styling */
    .stApp {
        background-color: var(--bg-main);
        background-image: 
            radial-gradient(circle at 10% 20%, rgba(16, 185, 129, 0.08) 0%, transparent 40%),
            radial-gradient(circle at 90% 60%, rgba(139, 92, 246, 0.08) 0%, transparent 40%);
        font-family: 'Outfit', sans-serif;
    }

    h1, h2, h3, h4, p, div, .stMarkdown {
        font-family: 'Outfit', sans-serif !important;
    }
    
    /* Headings */
    h1 {
        font-weight: 700;
        letter-spacing: -0.02em;
        background: linear-gradient(135deg, #fff 0%, #a1a1aa 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    
    h2, h3 {
        font-weight: 600;
        color: var(--text-primary);
    }

    /* Glass Cards */
    .glass-card {
        background: var(--glass-panel);
        backdrop-filter: blur(20px);
        -webkit-backdrop-filter: blur(20px);
        border: 1px solid var(--glass-border);
        border-radius: 24px;
        padding: 30px;
        margin-bottom: 24px;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.2);
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    
    .glass-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 12px 40px rgba(0, 0, 0, 0.3);
        border-color: rgba(255, 255, 255, 0.15);
    }

    /* Minimal Habit Row */
    .habit-row {
        background: rgba(255,255,255,0.02);
        border-radius: 16px; 
        padding: 12px 16px; 
        margin-bottom: 12px;
        border: 1px solid transparent;
        transition: all 0.2s;
    }
    .habit-row:hover {
        background: rgba(255,255,255,0.04);
        border-color: rgba(255,255,255,0.05);
    }

    /* Metrics & Stats */
    .metric-value { 
        font-size: 2.8rem; 
        font-weight: 700; 
        letter-spacing: -1px;
        color: white;
        text-shadow: 0 0 40px rgba(16, 185, 129, 0.3);
    }
    .metric-label { 
        font-size: 0.85rem; 
        color: var(--text-secondary); 
        text-transform: uppercase; 
        letter-spacing: 1px; 
        font-weight: 500;
    }

    /* Status Pills */
    .status-pill {
        padding: 4px 10px;
        border-radius: 20px;
        font-size: 0.7rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    .status-pill.high { background: rgba(239, 68, 68, 0.2); color: #fca5a5; border: 1px solid rgba(239, 68, 68, 0.2); }
    .status-pill.medium { background: rgba(59, 130, 246, 0.2); color: #93c5fd; border: 1px solid rgba(59, 130, 246, 0.2); }
    .status-pill.low { background: rgba(16, 185, 129, 0.2); color: #6ee7b7; border: 1px solid rgba(16, 185, 129, 0.2); }

    /* Custom Streamlit Overrides */
    [data-testid="stSidebar"] {
        background-color: #09090b;
        border-right: 1px solid rgba(255,255,255,0.05);
    }
    
    div[data-testid="stExpander"] {
        background: transparent;
        border: none;
    }

</style>
""", unsafe_allow_html=True)

# --- UI Components ---

def sidebar_manager():
    with st.sidebar:
        st.markdown("### 🧬 Helix Manager")
        
        # --- Master Streak Display ---
        # --- Master Streak Display ---
        global_streak = db.get_global_streak()
        st.markdown(f"""
        <div style="background: linear-gradient(135deg, rgba(16, 185, 129, 0.15) 0%, rgba(16, 185, 129, 0.05) 100%); 
                    padding: 24px; border-radius: 20px; margin-bottom: 24px; 
                    text-align: center; border: 1px solid rgba(16, 185, 129, 0.2);
                    box-shadow: 0 10px 30px -10px rgba(16, 185, 129, 0.15);">
            <div style="font-size: 0.8rem; text-transform: uppercase; letter-spacing: 1.5px; color: #a1a1aa; margin-bottom: 8px;">Current Streak</div>
            <div style="font-size: 3rem; font-weight: 800; line-height: 1; color: #10b981; text-shadow: 0 0 20px rgba(16, 185, 129, 0.2);">{global_streak}</div>
            <div style="font-size: 0.9rem; font-weight: 500; color: #34d399; margin-top: 5px;">DAYS ON FIRE</div>
        </div>
        """, unsafe_allow_html=True)

        
        with st.expander("Add New Habit", expanded=False):
            with st.form("add_habit_form"):
                name = st.text_input("Habit Name", placeholder="e.g. Deep Work")
                col1, col2 = st.columns(2)
                category = col1.selectbox("Category", ["Health", "Productivity", "Learning", "Mindfulness"])
                priority = col2.selectbox("Priority", ["High", "Medium", "Low"])
                
                if st.form_submit_button("Create Habit"):
                    if db.add_habit(name, category, priority):
                        st.success(f"Added {name}!")
                        st.rerun()
                    else:
                        st.error("Habit already exists!")
        
        st.markdown("---")
        st.markdown("### Your Habits")
        habits = db.get_all_habits()
        if not habits.empty:
            for _, h in habits.iterrows():
                with st.container():
                    c1, c2 = st.columns([0.8, 0.2])
                    c1.markdown(f"**{h['name']}**")
                    c1.markdown(f"<span class='status-pill {h['priority'].lower()}'>{h['priority']}</span> • {h['category']}", unsafe_allow_html=True)
                    if c2.button("🗑️", key=f"del_{h['id']}"):
                        db.delete_habit(h['id'])
                        st.rerun()
                    st.markdown("---")

def weekly_planner():
    st.markdown("## 🗓️ Intelligent Planner")
    
    # Date Navigation
    today = date.today()
    current_week_start = today - timedelta(days=today.weekday())
    
    week_offset = st.number_input("Week Offset", min_value=-52, max_value=4, value=0, step=1, label_visibility="collapsed")
    week_start = current_week_start + timedelta(weeks=week_offset)
    days = [week_start + timedelta(days=i) for i in range(7)]
    
    # Header Grid (Wrapped in Glass Card)
    st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
    
    cols = st.columns([2.5] + [1]*7)
    cols[0].write("")
    for i, d in enumerate(days):
        color = "--accent-primary" if d == today else "--text-muted"
        opacity = "1" if d == today else "0.7"
        cols[i+1].markdown(
            f"<div style='text-align:center; color: var({color}); opacity: {opacity}'>"
            f"<div style='font-size:0.8rem'>{d.strftime('%a').upper()}</div>"
            f"<div style='font-size:1.2rem; font-weight:700'>{d.day}</div>"
            "</div>", unsafe_allow_html=True)

    # Habits Grid
    habits = db.get_all_habits()
    if habits.empty:
        st.info("No habits defined. Add one in the sidebar!")
        return

    # Fetch logs for this week efficiently
    logs = db.get_logs(week_start, days[-1])
    
    for _, h in habits.iterrows():
            # Wrapper for the Habit Row
            st.markdown(f"""<div class='habit-row'>""", unsafe_allow_html=True)
            
            row = st.columns([2.5] + [1]*7)
            
            # Habit Info
            with row[0]:
                st.markdown(f"<div style='margin-top: 5px; font-weight: 500; font-size: 1.05rem;'>{h['name']}</div>", unsafe_allow_html=True)
                streak = db.get_streak_data(h['id'])
                st.caption(f"🔥 {streak} day streak")

            # Daily Checks
            for i, d in enumerate(days):
                with row[i+1]:
                    # Check status
                    is_done = not logs[(logs['habit_id'] == h['id']) & (logs['log_date'] == d)].empty
                    
                    # Unique Key
                    key = f"{h['id']}_{d}"
                    
                    # Interaction using a centered layout
                    st.markdown("<div style='display: flex; justify-content: center;'>", unsafe_allow_html=True)
                    val = st.checkbox("Done", value=is_done, key=key, label_visibility="collapsed")
                    st.markdown("</div>", unsafe_allow_html=True)
                    
                    if val != is_done:
                        db.update_habit_status(h['id'], d, val)
                        if val:
                            st.toast(f"Great job on {h['name']}! 🎉")
                        st.rerun()
            
            st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("</div>", unsafe_allow_html=True) # End Glass Card

# --- Advanced Analytics Engine ---
# --- Advanced Analytics Engine (Pure Logic) ---
def calculate_progress_logic(start_date, end_date, logs, habits):
    """
    Pure Function: Calculates progress stats from dataframes.
    No side effects. No DB calls inside.
    """
    if habits.empty:
        return {
            "percent": 0.0, "earned": 0, "potential": 0, 
            "start": start_date, "end": end_date, "debug_table": pd.DataFrame()
        }

    # Weights
    weights = {'High': 3, 'Medium': 2, 'Low': 1}
    total_potential = 0
    total_earned = 0
    debug_rows = []
    
    # Range is inclusive
    # Guard: End date cannot be in future? (Assumed handled by caller)
    days_in_range = (end_date - start_date).days + 1
    
    if days_in_range < 1:
        days_in_range = 1 # Safety

    # Ensure date column is correct type (Safety check)
    if not logs.empty and not isinstance(logs['log_date'].iloc[0], (date, datetime)):
         # Fallback if DB didn't normalize
        try:
            logs = logs.copy() 
            logs['log_date'] = pd.to_datetime(logs['log_date']).dt.date
        except Exception:
            pass

    for _, h in habits.iterrows():
        w = weights.get(h['priority'], 1)
        
        # 1. Expectation: Weight * Days
        habit_potential = w * days_in_range
        total_potential += habit_potential
        
        # 2. Reality: Count logs within strict date range
        # Efficient filtering (assuming logs are already somewhat filtered, but being safe)
        if not logs.empty:
            # Mask
            mask = (logs['habit_id'] == h['id']) & \
                   (logs['log_date'] >= start_date) & \
                   (logs['log_date'] <= end_date)
            
            habit_logs = logs[mask]
            habit_earned = len(habit_logs) * w
        else:
            habit_earned = 0
            
        total_earned += habit_earned
        
        debug_rows.append({
            "Habit": h['name'],
            "Weight": w,
            "Expected": days_in_range,
            "Actual": habit_earned // w if w > 0 else 0,
            "Pts Earned": habit_earned,
            "Pts Possible": habit_potential
        })

    # 3. Percentage
    if total_potential == 0:
        percent = 0.0
    else:
        percent = (total_earned / total_potential) * 100.0
        
    return {
        "percent": min(percent, 100.0),
        "earned": total_earned,
        "potential": total_potential,
        "period_label": f"{start_date} to {end_date}",
        "debug_table": pd.DataFrame(debug_rows)
    }

def render_strict_bar(label, metrics):
    score = metrics['percent']
    
    # 5. Visual Logic (Driven by Data)
    if score >= 75:
        main_color = "#10b981" # Green
    elif score >= 40:
        main_color = "#facc15" # Yellow
    else:
        main_color = "#ef4444" # Red
        
    # Plotly Bar
    fig = go.Figure()
    
    # Background (Empty)
    fig.add_trace(go.Bar(
        x=[100], y=[""], orientation='h',
        marker=dict(color='rgba(255,255,255,0.05)', line=dict(width=0)),
        hoverinfo='skip'
    ))
    
    # Foreground (Filled)
    fig.add_trace(go.Bar(
        x=[score], y=[""], orientation='h',
        marker=dict(color=main_color, line=dict(width=0)),
        hovertemplate=f"<b>{label}</b><br>Score: {score:.1f}%<br>Points: {metrics['earned']} / {metrics['potential']}<extra></extra>"
    ))

    fig.update_layout(
        xaxis=dict(range=[0, 100], showgrid=False, zeroline=False, showticklabels=False, fixedrange=True),
        yaxis=dict(showgrid=False, showticklabels=False, fixedrange=True),
        margin=dict(l=0, r=0, t=15, b=0),
        height=40,
        plot_bgcolor='rgba(0,0,0,0)',
        paper_bgcolor='rgba(0,0,0,0)',
        barmode='overlay',
        showlegend=False
    )
    
    # UI Layout
    c1, c2 = st.columns([0.25, 0.75])
    with c1:
        st.markdown(f"**{label}**")
        st.caption(f"{score:.1f}%")
    with c2:
        st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
def analytics_dashboard():
    st.markdown("## 📊 Strict Analytics Console")
    
    st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
    # --- Productivity Bars ---
    st.markdown("### 🚀 Real-Time Progress")
    
    today = date.today()
    
    # 1. Centralized Data Fetch (Optimized)
    # Fetch enough history for Monthly view (e.g., from 1st of month)
    # But for safety, let's fetch last 35 days to cover month + buffer
    start_buffer = today - timedelta(days=35)
    
    # DATA SOURCE: Real DB
    logs_df = get_analytics_data(start_buffer, today)
    habits_df = db.get_all_habits()
    
    if habits_df.empty:
        st.info("No habits defined yet.")
        return

    # 2. Date Ranges
    # Daily
    d_start = today
    d_end = today
    
    # Weekly (Mon-Today)
    w_start = today - timedelta(days=today.weekday())
    w_end = today
    
    # Monthly (1st-Today)
    m_start = today.replace(day=1)
    m_end = today
    
    # 3. Calculate via Pure Function
    metrics_day = calculate_progress_logic(d_start, d_end, logs_df, habits_df)
    metrics_week = calculate_progress_logic(w_start, w_end, logs_df, habits_df)
    metrics_month = calculate_progress_logic(m_start, m_end, logs_df, habits_df)

    # 4. Render
    render_strict_bar("Today", metrics_day)
    render_strict_bar("This Week", metrics_week)
    render_strict_bar("Month", metrics_month)
    
    st.markdown("---")

    # Interactive Charts
    # logs_df is already fetched!
    if not logs_df.empty:
        # Heatmap
        st.markdown("### Activity Heatmap")
        daily = logs_df.groupby('log_date').size().reset_index(name='count')
        fig = px.bar(daily, x='log_date', y='count', color='count', 
                     color_continuous_scale=['#0f172a', '#10b981', '#facc15'])
        fig.update_layout(plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)', font_color='#a1a1aa')
        st.plotly_chart(fig, use_container_width=True)

    else:
        st.info("No activity data yet. Start tracking to see your history!")

    st.markdown("</div>", unsafe_allow_html=True) # End Glass Card

    # --- Strict Debug Layer ---
    with st.expander("🛠️ Internal Logic Debugger (Raw Data)", expanded=True):
        st.markdown("### 🔍 Verification Data")
        st.info("This table shows EXACTLY how your score is calculated. If 'Actual Logs' matches your checks, the system is 100% correct.")
        
        tab_d, tab_w, tab_m = st.tabs(["Daily Logic", "Weekly Logic", "Monthly Logic"])
        
        with tab_d:
            st.dataframe(metrics_day['debug_table'], use_container_width=True)
            st.caption(f"Total Reference: {metrics_day['earned']} Earned / {metrics_day['potential']} Potential")
            
        with tab_w:
            st.dataframe(metrics_week['debug_table'], use_container_width=True)
            st.caption(f"Total Reference: {metrics_week['earned']} Earned / {metrics_week['potential']} Potential")
            
        with tab_m:
            st.dataframe(metrics_month['debug_table'], use_container_width=True)

# --- Tools & Resources ---
def render_tools_page():
    st.markdown("## 🛠️ Tools & Knowledge Base")
    
    t1, t2 = st.tabs(["🧬 Health Calculator", "🤗 AI Tools Guide"])
    
    with t1:
        st.markdown("### Body Mass Index (BMI) Calculator")
        with st.container():
            st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
            c1, c2 = st.columns(2)
            with c1:
                weight = st.number_input("Weight (kg)", min_value=1.0, value=70.0, step=0.1)
            with c2:
                height = st.number_input("Height (cm)", min_value=1.0, value=170.0, step=0.1)
                
            if st.button("Calculate BMI"):
                height_m = height / 100
                bmi = weight / (height_m ** 2)
                
                # Evaluation
                if bmi < 18.5:
                    status = "Underweight"
                    color = "#3b82f6" # Blue
                elif 18.5 <= bmi < 24.9:
                    status = "Normal Weight"
                    color = "#10b981" # Green
                elif 25 <= bmi < 29.9:
                    status = "Overweight"
                    color = "#facc15" # Yellow
                else:
                    status = "Obese"
                    color = "#ef4444" # Red
                    
                st.markdown(f"""
                <div style="text-align:center; padding: 20px;">
                    <h1 style="color:{color}; font-size: 4rem; margin:0;">{bmi:.1f}</h1>
                    <div style="font-size: 1.5rem; color: {color}; text-transform: uppercase; font-weight:bold;">{status}</div>
                </div>
                """, unsafe_allow_html=True)
                
                # Gauge Bar
                st.progress(min(bmi / 40, 1.0))
            st.markdown("</div>", unsafe_allow_html=True)

    with t2:
        st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
        st.markdown("### Hugging Face AI Tools Summary")
        st.info("Hugging Face is the 'GitHub of AI', hosting thousands of pre-trained models. Here is a quick guide to what they do.")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.markdown("### 📝 NLP")
            st.markdown("**Natural Language Processing**")
            st.markdown("""
            *   **BERT/RoBERTa**: Understanding text & sentiment.
            *   **GPT-2/GPT-Neo**: Generating text.
            *   **T5**: Translation & Summarization.
            """)
            
        with col2:
            st.markdown("### 👁️ Vision")
            st.markdown("**Computer Vision**")
            st.markdown("""
            *   **ViT (Vision Transformer)**: Classifying images.
            *   **Stable Diffusion**: Generating art from text.
            *   **DETR**: Object detection in photos.
            """)
            
        with col3:
            st.markdown("### 🎙️ Audio")
            st.markdown("**Audio Processing**")
            st.markdown("""
            *   **Whisper**: Super-accurate Speech-to-Text.
            *   **AudioLDM**: Generating sound effects from text.
            *   **Wav2Vec**: Speech recognition.
            """)
        st.markdown("</div>", unsafe_allow_html=True)

# --- Main App ---
sidebar_manager()

tab_planner, tab_analytics, tab_tools = st.tabs(["⚡ Intelligent Planner", "📊 Analytics Console", "🛠️ Tools & AI"])

with tab_planner:
    weekly_planner()

with tab_analytics:
    analytics_dashboard()
    
with tab_tools:
    render_tools_page()
