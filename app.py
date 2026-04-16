import os
import io
import zipfile
import sys
import time
import streamlit as st
import streamlit.components.v1 as components
from dotenv import load_dotenv

# Import your ConferaX modules
from crew import run_conferax, print_serpapi_summary
from html_generator import generate_html_report
from agent_graph_export import generate_pipeline_png
from data_extractor import extract_chart_data_to_json

load_dotenv()

# ─────────────────────────────────────────────────────────────
# 1. LIVE AGENT TRACKER (Intercepts CrewAI Terminal Output)
# ─────────────────────────────────────────────────────────────
class StreamlitAgentTracker:
    def __init__(self, status_widget):
        self.status_widget = status_widget
        self.start_time = time.time()
        self.completed_tasks = 0
        self.current_agent = "Orchestrator Agent"
        self.original_stdout = sys.stdout 
        
    def write(self, text):
        # Listen for CrewAI's announcement of a new agent
        if "Working Agent:" in text:
            self.current_agent = text.split("Working Agent:")[-1].strip().replace("=", "").strip()
            self.update_ui()
            
        # Listen for when an agent finishes a task
        elif "Task output:" in text or "Finished chain." in text:
            self.completed_tasks += 1
            self.update_ui()

    def update_ui(self):
        elapsed = int(time.time() - self.start_time)
        mins, secs = divmod(elapsed, 60)
        timer = f"[{mins:02d}:{secs:02d}]"
        
        self.status_widget.update(
            label=f"⏳ Phase {self.completed_tasks + 1} | **{self.current_agent}** is thinking... {timer}",
            state="running"
        )

    def flush(self):
        pass 

# ─────────────────────────────────────────────────────────────
# 2. PAGE SETUP & SECRETS
# ─────────────────────────────────────────────────────────────
st.set_page_config(page_title="ConferaX v3.0", page_icon="⚡", layout="wide")

# Fetch all 3 API Keys
NVIDIA_API_KEY = st.secrets.get("NVIDIA_API_KEY", os.getenv("NVIDIA_API_KEY"))
TAVILY_API_KEY = st.secrets.get("TAVILY_API_KEY", os.getenv("TAVILY_API_KEY"))
SERPER_API_KEY = st.secrets.get("SERPER_API_KEY", os.getenv("SERPER_API_KEY"))

# Push to environment
if NVIDIA_API_KEY: os.environ["NVIDIA_API_KEY"] = NVIDIA_API_KEY
if TAVILY_API_KEY: os.environ["TAVILY_API_KEY"] = TAVILY_API_KEY
if SERPER_API_KEY: os.environ["SERPER_API_KEY"] = SERPER_API_KEY

st.title("⚡ ConferaX v3.0 — Autonomous Conference Intelligence")
st.markdown("14 Agents | Prediction Engine | Outreach | Decision Layer")

if not NVIDIA_API_KEY:
    st.error("❌ NVIDIA_API_KEY is missing. App cannot run.")
    st.stop()
if not TAVILY_API_KEY or not SERPER_API_KEY:
    st.warning("⚠️ Tavily or Serper API keys are missing. Web search tools may fail.")

# ─────────────────────────────────────────────────────────────
# 3. UI SIDEBAR (Replaces terminal inputs)
# ─────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("⚙️ Event Parameters")
    event_category = st.text_input("Event Category", "AI & Technology")
    geography_region = st.text_input("Target Region", "Delhi, India")
    target_audience_size = st.text_input("Audience Size", "1000")
    event_date_range = st.text_input("Event Date", "May 4, 2026")
    expected_duration = st.selectbox("Duration", ["Half-day", "1 day", "2 days", "3 days"], index=1)
    event_format = st.selectbox("Format", ["Summit", "Conference", "Expo", "Workshop", "Hybrid"], index=0)
    budget_range = st.text_input("Budget Range", "₹1 Crore INR")
    expected_audience_persona = st.text_area("Audience Persona", "Founders, developers, investors")
    venue_preference_constraints = st.text_input("Venue Preferences", "Indoor, premium, city-center")
    sponsor_priority = st.text_input("Sponsor Priority", "Tech companies and VCs")
    speaker_priority = st.text_area("Speaker Priority", "Global AI thought leaders and practitioners")
    ticketing_intent = st.selectbox("Ticketing Intent", ["Tiered pricing", "Free", "Paid", "Invite-only"], index=0)
    organizer_objective = st.text_area("Organizer Objective", "Brand building and community growth")
    hard_constraints = st.text_area("Hard Constraints", "English primary, wheelchair accessible, max 2000 capacity")
    
    launch_button = st.button("🚀 Launch ConferaX Engine", type="primary", use_container_width=True)

# ─────────────────────────────────────────────────────────────
# 4. EXECUTION & FILE BUNDLING
# ─────────────────────────────────────────────────────────────
if launch_button:
    inputs = {
        "event_category": event_category, "geography_region": geography_region,
        "target_audience_size": target_audience_size, "event_date_range": event_date_range,
        "expected_duration": expected_duration, "event_format": event_format,
        "budget_range": budget_range, "expected_audience_persona": expected_audience_persona,
        "venue_preference_constraints": venue_preference_constraints, "sponsor_priority": sponsor_priority,
        "speaker_priority": speaker_priority, "ticketing_intent": ticketing_intent,
        "organizer_objective": organizer_objective, "hard_constraints": hard_constraints,
    }

    pipeline_start_time = time.time()

    with st.status("🚀 Initializing ConferaX Engine...", expanded=True) as status:
        st.write("Waking up AI pipeline...")
        
        # Activate UI Tracker
        tracker = StreamlitAgentTracker(status)
        sys.stdout = tracker  # Hijack terminal output
        
        try:
            results = run_conferax(inputs)
        finally:
            sys.stdout = tracker.original_stdout # Restore terminal output
            
        # Calculate Final Time
        total_time = int(time.time() - pipeline_start_time)
        total_mins, total_secs = divmod(total_time, 60)
        
        st.write(f"✅ Total Time Taken: **{total_mins}m {total_secs}s**")
        st.write(f"✅ Total Phases Completed: **{tracker.completed_tasks}**")
        
        # Extract Dashboard Data
        st.write("Extracting Dashboard Data...")
        extracted_json_data = extract_chart_data_to_json(results, inputs)
        prediction_data = results.get("prediction_data", None)
        report_content = results.get("final_report", "")
        
        # Generate HTML
        raw_html = generate_html_report(
            report_content=report_content, inputs=inputs, results=results,
            prediction_data=prediction_data, extracted_chart_data=extracted_json_data
        )

        # Generate Graph
        st.write("Drawing Agent Pipeline Graph...")
        graph_bytes = None
        try:
            generate_pipeline_png("temp_pipeline.png")
            with open("temp_pipeline.png", "rb") as f:
                graph_bytes = f.read()
            os.remove("temp_pipeline.png")
        except Exception as e:
            st.warning("Could not generate pipeline graph.")
            
        status.update(label=f"✅ Engine Complete! ({total_mins}m {total_secs}s)", state="complete", expanded=False)

    st.divider()

    # Print SerpAPI Summary using your function (redirecting to string buffer)
    st.subheader("🔍 Research Summary")
    with st.expander("View Phase 0 Search Data"):
        old_stdout = sys.stdout
        new_stdout = io.StringIO()
        sys.stdout = new_stdout
        try:
            print_serpapi_summary(results)
        finally:
            sys.stdout = old_stdout
        summary_output = new_stdout.getvalue()
        if summary_output.strip():
            st.text(summary_output)
        else:
            st.write("No SerpAPI summary generated.")

    # Render HTML
    st.subheader("📊 Interactive Intelligence Report")
    components.html(raw_html, height=1000, scrolling=True)

    # ─────────────────────────────────────────────────────────────
    # 5. CREATE THE ZIP FILE FOR DOWNLOAD
    # ─────────────────────────────────────────────────────────────
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
        
        # Add HTML
        zip_file.writestr("conferax_report.html", raw_html)
        
        # Add PNG Graph
        if graph_bytes:
            zip_file.writestr("agent_pipeline.png", graph_bytes)
            
        # Add all Agent Output Texts
        file_map = {
            "01_strategy_profile.txt": "strategy_profile", "02_research_output.txt": "research_output",
            "03a_sponsor_output.txt": "sponsor_output", "03b_exhibitor_output.txt": "exhibitor_output",
            "04_speaker_output.txt": "speaker_output", "05_venue_output.txt": "venue_output",
            "06_pricing_output.txt": "pricing_output", "07_gtm_output.txt": "gtm_output",
            "08_ops_output.txt": "ops_output", "09_devils_advocate.txt": "devils_advocate_output",
            "10_self_reflection.txt": "self_reflection_output", "11_outreach_emails.txt": "outreach_output",
            "12_decisions.txt": "decision_output", "13_final_report.txt": "final_report",
        }
        for filename, key in file_map.items():
            content = results.get(key, "")
            if content:
                zip_file.writestr(filename, content)

    st.download_button(
        label="📦 Download ALL Outputs (.zip Folder)",
        data=zip_buffer.getvalue(),
        file_name="ConferaX_Intelligence_Folder.zip",
        mime="application/zip",
        type="primary",
        use_container_width=True
    )