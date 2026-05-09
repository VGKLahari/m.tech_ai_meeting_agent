from fastapi import FastAPI, UploadFile, File
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import shutil
import threading
import os

from app.pipelines.meeting_pipeline import MeetingPipeline
from app.api.task_routes import router as task_router
from app.api.admin_routes import router as admin_router
from app.api.jira_webhooks import router as jira_webhooks_router
from app.agents.reminder_agent import ReminderAgent
from app.agents.jira_monitor_agent import JiraMonitorAgent


# -------------------------
# 🚀 Initialize App
# -------------------------
app = FastAPI()

# include routes
app.include_router(task_router)
app.include_router(admin_router)
app.include_router(jira_webhooks_router)

# Mount static files
static_dir = os.path.join(os.path.dirname(__file__), "..", "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

# initialize pipeline
pipeline = MeetingPipeline()

# initialize agents
reminder_agent = ReminderAgent()

# Initialize Jira Monitor Agent with your Jira credentials
# Update these with your actual Jira instance details
jira_monitor = JiraMonitorAgent(
    jira_url="https://aimeetingagent2001.atlassian.net",
    email="aimeetingagent2001@gmail.com",
    api_token="ATATT3xFfGF0QkoFGyIlaZc8Qp4vpLPM4EqJftdT0rmI8QjTapQeeR0GvzoTcj6JPoYw9YTZxHh7woSUY-CqAXCGB5MXouSfyZUnzhw3q1754efKVg9tQujd3Y3cS4GzCuWfN5BoLOsm47Yo-HprINBNjX1tqfkeXr-PQcsp92DKeqQvlt-Voq8=67B0E88C"
)


# -------------------------
# 🤖 Start Agents
# -------------------------
def start_reminder_agent():
    reminder_agent.run_loop()


def start_jira_monitor():
    # Check for closed Jira tickets every 5 minutes
    jira_monitor.run_loop(check_interval=300)


@app.on_event("startup")
def startup_event():
    print("🚀 Starting Reminder Agent...")
    threading.Thread(target=start_reminder_agent, daemon=True).start()
    
    print("🚀 Starting Jira Monitor Agent...")
    threading.Thread(target=start_jira_monitor, daemon=True).start()


# -------------------------
# 🏠 Health Check
# -------------------------
@app.get("/")
def health():
    return {"status": "AI Meeting Agent Running"}


# -------------------------
# 📊 Admin Dashboard
# -------------------------
@app.get("/admin")
def admin_dashboard():
    """Serve admin dashboard"""
    admin_ui_path = os.path.join(os.path.dirname(__file__), "..", "static", "admin_dashboard.html")
    if os.path.exists(admin_ui_path):
        return FileResponse(admin_ui_path, media_type="text/html")
    return {"error": "Admin dashboard not found"}


# -------------------------
# 🎤 Upload API
# -------------------------
@app.post("/upload")
async def upload_audio(file: UploadFile = File(...)):

    save_path = f"temp_{file.filename}"

    with open(save_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    result = pipeline.process_meeting(save_path)

    return result