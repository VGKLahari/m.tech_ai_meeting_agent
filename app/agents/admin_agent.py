import json
from app.nlp.llm_client import LLMClient
from app.knowledge_graph.neo4j_client import Neo4jClient
from datetime import datetime


class AdminAgent:
    """Parse natural language questions and execute appropriate queries"""

    def __init__(self):
        self.llm = LLMClient()
        self.graph = Neo4jClient()

    def ask(self, question: str):
        """Process a natural language question and return results"""

        # Step 1: Use LLM to understand the question
        intent = self._parse_intent(question)
        
        # Step 2: Execute appropriate query
        result = self._execute_query(intent, question)

        return result

    def _parse_intent(self, question: str):
        """Use LLM to determine what type of query this is"""

        prompt = f"""
        Classify this question into one of these categories and extract parameters:
        - PENDING_TODAY: Tasks pending today
        - PENDING_ALL: All pending tasks
        - DEVELOPER_TASKS: Tasks for a specific developer
        - OVERDUE: Overdue tasks
        - MEETING_TASKS: Tasks from a meeting
        - UPCOMING: Tasks in next X days

        Question: {question}

        Respond in JSON format:
        {{"intent": "CATEGORY", "developer_name": "name or null", "days": "number or null"}}
        """

        response = self.llm.generate(prompt)
        
        try:
            # Extract JSON from response
            json_str = response.strip()
            if "```" in json_str:
                json_str = json_str.split("```")[1].replace("json", "").strip()
            intent = json.loads(json_str)
            return intent
        except:
            return {"intent": "PENDING_ALL"}

    def _execute_query(self, intent, question: str):
        """Execute the appropriate database query based on intent"""

        intent_type = intent.get("intent", "PENDING_ALL")

        try:
            if intent_type == "PENDING_TODAY":
                return self._get_tasks_today()
            
            elif intent_type == "PENDING_ALL":
                return self._get_all_pending_tasks()
            
            elif intent_type == "DEVELOPER_TASKS":
                dev_name = intent.get("developer_name", "")
                return self._get_developer_tasks(dev_name)
            
            elif intent_type == "OVERDUE":
                return self._get_overdue_tasks()
            
            elif intent_type == "UPCOMING":
                days = intent.get("days", 7)
                return self._get_upcoming_tasks(days)
            
            else:
                return self._get_all_pending_tasks()

        except Exception as e:
            return {"error": str(e), "results": []}

    def _get_tasks_today(self):
        """Get all tasks due today"""
        
        today = datetime.now().strftime("%Y-%m-%d")
        
        query = """
        MATCH (d:Developer)-[:ASSIGNED_TO]->(t:Task)
        WHERE t.deadline = $today AND t.status = "pending"
        RETURN d.name AS owner, t.name AS task, t.deadline AS deadline
        """

        with self.graph.driver.session() as session:
            result = session.run(query, today=today)
            tasks = [dict(r) for r in result]

        return {
            "question": "What tasks are pending today?",
            "count": len(tasks),
            "results": tasks
        }

    def _get_all_pending_tasks(self):
        """Get all pending tasks"""
        
        query = """
        MATCH (d:Developer)-[:ASSIGNED_TO]->(t:Task)
        WHERE t.status = "pending"
        RETURN d.name AS owner, t.name AS task, t.deadline AS deadline
        ORDER BY t.deadline ASC
        """

        with self.graph.driver.session() as session:
            result = session.run(query)
            tasks = [dict(r) for r in result]

        return {
            "question": "What are all pending tasks?",
            "count": len(tasks),
            "results": tasks
        }

    def _get_developer_tasks(self, developer_name: str):
        """Get tasks for a specific developer"""
        
        query = """
        MATCH (d:Developer {name: $name})-[:ASSIGNED_TO]->(t:Task)
        WHERE t.status = "pending"
        RETURN d.name AS owner, t.name AS task, t.deadline AS deadline, t.status AS status
        """

        with self.graph.driver.session() as session:
            result = session.run(query, name=developer_name)
            tasks = [dict(r) for r in result]

        return {
            "question": f"What tasks are assigned to {developer_name}?",
            "count": len(tasks),
            "results": tasks
        }

    def _get_overdue_tasks(self):
        """Get tasks that are overdue"""
        
        today = datetime.now().strftime("%Y-%m-%d")
        
        query = """
        MATCH (d:Developer)-[:ASSIGNED_TO]->(t:Task)
        WHERE t.deadline < $today AND t.status = "pending"
        RETURN d.name AS owner, t.name AS task, t.deadline AS deadline
        ORDER BY t.deadline ASC
        """

        with self.graph.driver.session() as session:
            result = session.run(query, today=today)
            tasks = [dict(r) for r in result]

        return {
            "question": "What tasks are overdue?",
            "count": len(tasks),
            "results": tasks
        }

    def _get_upcoming_tasks(self, days: int = 7):
        """Get tasks due in the next N days"""
        
        today = datetime.now()
        
        query = """
        MATCH (d:Developer)-[:ASSIGNED_TO]->(t:Task)
        WHERE t.status = "pending"
        RETURN d.name AS owner, t.name AS task, t.deadline AS deadline
        ORDER BY t.deadline ASC
        """

        with self.graph.driver.session() as session:
            result = session.run(query)
            all_tasks = [dict(r) for r in result]

        # Filter to only upcoming tasks
        upcoming = []
        for task in all_tasks:
            try:
                deadline = datetime.strptime(task["deadline"], "%Y-%m-%d")
                days_until = (deadline - today).days
                if 0 <= days_until <= days:
                    upcoming.append(task)
            except:
                pass

        return {
            "question": f"What tasks are due in the next {days} days?",
            "count": len(upcoming),
            "results": upcoming
        }
