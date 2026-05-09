import os
from neo4j import GraphDatabase


class Neo4jClient:

    def __init__(self):
        neo4j_uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
        neo4j_user = os.getenv("NEO4J_USER", "neo4j")
        neo4j_password = os.getenv("NEO4J_PASSWORD", "your-neo4j-password")

        self.driver = GraphDatabase.driver(
            neo4j_uri,
            auth=(neo4j_user, neo4j_password)
        )

    def store_task(self, meeting_id, task, owner, parsed_deadline, original_deadline):

        # Create unique task ID per developer to avoid sharing task nodes
        task_id = f"{task}_{owner}_{meeting_id}"

        query = """
        MERGE (m:Meeting {id:$meeting_id})
        MERGE (d:Developer {name:$owner})
        MERGE (t:Task {id:$task_id})

        SET t.name = $task,
            t.deadline = $parsed_deadline,
            t.original_deadline = $original_deadline,
            t.status = "pending",
            t.owner = $owner

        MERGE (m)-[:DISCUSSED_TASK]->(t)
        MERGE (d)-[:ASSIGNED_TO]->(t)
        """

        with self.driver.session() as session:
            session.run(
                query,
                meeting_id=meeting_id,
                task=task,
                owner=owner,
                task_id=task_id,
                parsed_deadline=parsed_deadline,
                original_deadline=original_deadline
            )

    def link_similar_tasks(self, task_name, meeting_id):
        """Optional: Link tasks with the same name from the same meeting"""
        
        query = """
        MATCH (t1:Task), (t2:Task)
        WHERE t1.name = $task_name AND t2.name = $task_name
          AND t1.id <> t2.id
          AND t1.id CONTAINS $meeting_id AND t2.id CONTAINS $meeting_id
        MERGE (t1)-[:SIMILAR_TO]->(t2)
        """

        with self.driver.session() as session:
            session.run(query, task_name=task_name, meeting_id=meeting_id)

    def store_jira_ticket(self, task_id, jira_ticket_key, jira_ticket_url):
        """
        Store Jira ticket information associated with a task
        
        Args:
            task_id: Task ID
            jira_ticket_key: Jira ticket key (e.g., 'TASK-123')
            jira_ticket_url: URL to the Jira ticket
        """
        
        query = """
        MATCH (t:Task {id:$task_id})
        SET t.jira_ticket_key = $jira_ticket_key,
            t.jira_ticket_url = $jira_ticket_url
        """

        with self.driver.session() as session:
            session.run(
                query,
                task_id=task_id,
                jira_ticket_key=jira_ticket_key,
                jira_ticket_url=jira_ticket_url
            )

    def update_task_status(self, task_id, status):
        """
        Update the status of a task
        
        Args:
            task_id: Task ID
            status: New status (e.g., 'pending', 'complete', 'in-progress')
        """
        
        query = """
        MATCH (t:Task {id:$task_id})
        SET t.status = $status
        """

        with self.driver.session() as session:
            session.run(query, task_id=task_id, status=status)

    def get_task_by_jira_ticket(self, jira_ticket_key):
        """
        Get task by Jira ticket key
        
        Args:
            jira_ticket_key: Jira ticket key (e.g., 'TASK-123')
            
        Returns:
            Task data or None
        """
        
        query = """
        MATCH (t:Task {jira_ticket_key:$jira_ticket_key})
        RETURN t.id AS id, t.name AS name, t.owner AS owner, t.status AS status
        """

        with self.driver.session() as session:
            result = session.run(query, jira_ticket_key=jira_ticket_key)
            record = result.single()
            
            if record:
                return {
                    "id": record["id"],
                    "name": record["name"],
                    "owner": record["owner"],
                    "status": record["status"]
                }
            
            return None