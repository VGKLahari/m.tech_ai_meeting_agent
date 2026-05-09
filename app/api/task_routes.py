from fastapi import APIRouter
from app.knowledge_graph.neo4j_client import Neo4jClient
from datetime import datetime

router = APIRouter()
graph = Neo4jClient()


# 1️⃣ Get tasks by developer
@router.get("/tasks/{developer}")
def get_tasks_by_developer(developer: str):

    query = """
    MATCH (d:Developer {name:$name})-[:ASSIGNED_TO]->(t:Task)
    RETURN t.name AS task, t.deadline AS deadline, t.status AS status
    """

    with graph.driver.session() as session:
        result = session.run(query, name=developer)

        tasks = []
        for record in result:
            tasks.append({
                "task": record["task"],
                "deadline": record["deadline"],
                "status": record["status"]
            })

    return {"developer": developer, "tasks": tasks}


# 2️⃣ Get tasks due today
@router.get("/tasks/today")
def get_tasks_today():

    today = datetime.now().strftime("%Y-%m-%d")

    query = """
    MATCH (t:Task)
    WHERE t.deadline = $today
    RETURN t.name AS task, t.deadline AS deadline
    """

    with graph.driver.session() as session:
        result = session.run(query, today=today)

        tasks = []
        for record in result:
            tasks.append({
                "task": record["task"],
                "deadline": record["deadline"]
            })

    return {"date": today, "tasks": tasks}


# 3️⃣ Get tasks from meeting
@router.get("/tasks/meeting/{meeting_id}")
def get_tasks_by_meeting(meeting_id: str):

    query = """
    MATCH (m:Meeting {id:$id})-[:DISCUSSED_TASK]->(t:Task)
    RETURN t.name AS task, t.deadline AS deadline, t.owner AS owner
    """

    with graph.driver.session() as session:
        result = session.run(query, id=meeting_id)

        tasks = []
        for record in result:
            tasks.append({
                "task": record["task"],
                "deadline": record["deadline"],
                "owner": record["owner"]
            })

    return {"meeting_id": meeting_id, "tasks": tasks}