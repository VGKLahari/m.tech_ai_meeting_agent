from fastapi import APIRouter
from app.agents.admin_agent import AdminAgent

router = APIRouter()
admin_agent = AdminAgent()


# 🤖 Admin Question API
@router.post("/admin/ask")
def admin_ask(query: dict):
    """
    Ask a natural language question about tasks
    
    Example: {"question": "What are all the tasks pending today?"}
    """
    
    question = query.get("question", "")
    
    if not question:
        return {"error": "No question provided"}

    result = admin_agent.ask(question)
    return result


@router.get("/admin/pending-today")
def pending_today():
    """Get tasks pending today"""
    return admin_agent._get_tasks_today()


@router.get("/admin/all-pending")
def all_pending():
    """Get all pending tasks"""
    return admin_agent._get_all_pending_tasks()


@router.get("/admin/overdue")
def overdue():
    """Get overdue tasks"""
    return admin_agent._get_overdue_tasks()


@router.get("/admin/upcoming/{days}")
def upcoming(days: int = 7):
    """Get tasks due in the next N days"""
    return admin_agent._get_upcoming_tasks(days)


@router.get("/admin/developer/{name}")
def developer_tasks(name: str):
    """Get tasks for a specific developer"""
    return admin_agent._get_developer_tasks(name)
