import time
from datetime import datetime
from app.knowledge_graph.neo4j_client import Neo4jClient
from app.integrations.jira_client import JiraClient


class JiraMonitorAgent:
    """
    Agent to monitor Jira tickets and update task status when tickets are closed
    """

    def __init__(
        self,
        jira_url: str = "https://aimeetingagent2001.atlassian.net",
        email: str = "aimeetingagent2001@gmail.com",
        api_token: str = "ATATT3xFfGF0QkoFGyIlaZc8Qp4vpLPM4EqJftdT0rmI8QjTapQeeR0GvzoTcj6JPoYw9YTZxHh7woSUY-CqAXCGB5MXouSfyZUnzhw3q1754efKVg9tQujd3Y3cS4GzCuWfN5BoLOsm47Yo-HprINBNjX1tqfkeXr-PQcsp92DKeqQvlt-Voq8=67B0E88C"
    ):
        self.graph = Neo4jClient()
        self.jira = JiraClient(
            jira_url=jira_url,
            email=email,
            api_token=api_token
        )

    def get_tasks_with_jira_tickets(self):
        """
        Get all pending tasks that have associated Jira tickets
        
        Returns:
            List of tasks with jira_ticket_key and task_id
        """
        
        query = """
        MATCH (t:Task)
        WHERE t.status = "pending" AND t.jira_ticket_key IS NOT NULL
        RETURN t.id AS task_id, t.name AS task_name, t.jira_ticket_key AS jira_ticket_key
        """

        with self.graph.driver.session() as session:
            result = session.run(query)

            return [
                {
                    "task_id": r["task_id"],
                    "task_name": r["task_name"],
                    "jira_ticket_key": r["jira_ticket_key"]
                }
                for r in result
            ]

    def check_and_update_status(self):
        """
        Check Jira tickets for closure and update task status accordingly
        """
        
        tasks = self.get_tasks_with_jira_tickets()

        for task in tasks:
            try:
                jira_ticket_key = task["jira_ticket_key"]
                
                # Check if ticket is closed
                if self.jira.is_ticket_closed(jira_ticket_key):
                    # Update task status to complete
                    self.graph.update_task_status(
                        task_id=task["task_id"],
                        status="complete"
                    )
                    
                    print(f"✅ Task '{task['task_name']}' marked as complete (Jira ticket {jira_ticket_key} closed)")
                else:
                    # Get current ticket status for logging
                    status = self.jira.get_ticket_status(jira_ticket_key)
                    print(f"📋 Task '{task['task_name']}' - Jira ticket {jira_ticket_key} status: {status}")

            except Exception as e:
                print(f"❌ Error checking ticket {task.get('jira_ticket_key')}: {e}")

    def run_loop(self, check_interval: int = 300):
        """
        Run continuous monitoring loop
        
        Args:
            check_interval: Interval in seconds between checks (default 5 minutes)
        """
        
        print("🚀 Jira Monitor Agent Started...")
        print(f"   Will check for closed tickets every {check_interval} seconds")

        while True:
            try:
                self.check_and_update_status()
            except Exception as e:
                print(f"❌ Error in Jira monitor loop: {e}")
            
            time.sleep(check_interval)
