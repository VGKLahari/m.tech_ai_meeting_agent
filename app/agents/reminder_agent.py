import time
from datetime import datetime
from app.knowledge_graph.neo4j_client import Neo4jClient
from app.utils.email_sender import create_jira_ticket, send_email


class ReminderAgent:

    def __init__(self):
        self.graph = Neo4jClient()
        self.sent = set()

    def get_tasks(self):

        query = """
        MATCH (d:Developer)-[:ASSIGNED_TO]->(t:Task)
        WHERE t.status = "pending"
        RETURN d.name AS owner, t.name AS task, t.deadline AS deadline, t.id AS task_id, t.jira_ticket_key AS jira_ticket_key, t.jira_ticket_url AS jira_ticket_url
        """

        with self.graph.driver.session() as session:
            result = session.run(query)

            return [
                {
                    "owner": r["owner"],
                    "task": r["task"],
                    "deadline": r["deadline"],
                    "task_id": r["task_id"],
                    "jira_ticket_key": r["jira_ticket_key"],
                    "jira_ticket_url": r["jira_ticket_url"]
                }
                for r in result
            ]

    def check_and_send(self):

        now = datetime.now()
        tasks = self.get_tasks()

        for task in tasks:

            try:
                # ✅ DATE → 8 PM default
                deadline = datetime.strptime(task["deadline"], "%Y-%m-%d")
                deadline = deadline.replace(hour=20, minute=0)

                time_diff = deadline - now
                hours_left = time_diff.total_seconds() / 3600
                days_left = (deadline.date() - now.date()).days

                email = "lahari.vundavalli@gmail.com"

                # -------------------------
                # 📅 2 / 1 day reminders
                # -------------------------
                if days_left in [2, 1]:
                    key = f"{task['task']}_{task['owner']}_{days_left}"

                    if key not in self.sent:
                        # Create Jira ticket on first reminder only if not already created
                        if not task.get("jira_ticket_key"):
                            self._create_jira_and_send_email(
                                task,
                                email,
                                f"Reminder ({days_left} day left): {task['task']}",
                                f"Task: {task['task']}\nDeadline: {deadline}",
                                deadline
                            )
                        else:
                            # Send reminder with existing Jira link
                            send_email(
                                "lahari.vundavalli@gmail.com",
                                f"Reminder ({days_left} day left): {task['task']}",
                                f"Task: {task['task']}\nDeadline: {deadline}",
                                jira_ticket_url=task.get("jira_ticket_url")
                            )
                        
                        self.sent.add(key)

                # -------------------------
                # 📅 SAME DAY
                # -------------------------
                if days_left == 0:

                    # 🔹 4 hr reminder
                    if 3.9 <= hours_left <= 4.1:
                        key = f"{task['task']}_{task['owner']}_4hr"

                        if key not in self.sent:
                            send_email(
                                "lahari.vundavalli@gmail.com",
                                f"Reminder (4 hrs left): {task['task']}",
                                f"Complete before 8 PM.\nDeadline: {deadline}",
                                jira_ticket_url=task.get("jira_ticket_url")
                            )
                            self.sent.add(key)

                    # 🔹 2 hr reminder
                    if 1.9 <= hours_left <= 2.1:
                        key = f"{task['task']}_{task['owner']}_2hr"

                        if key not in self.sent:
                            send_email(
                                "lahari.vundavalli@gmail.com",
                                f"Reminder (2 hrs left): {task['task']}",
                                f"Only 2 hours left.\nDeadline: {deadline}",
                                jira_ticket_url=task.get("jira_ticket_url")
                            )
                            self.sent.add(key)

                    # 🔹 1 hr reminder
                    if 0.9 <= hours_left <= 1.1:
                        key = f"{task['task']}_{task['owner']}_1hr"

                        if key not in self.sent:
                            send_email(
                                "lahari.vundavalli@gmail.com",
                                f"Reminder (1 hr left): {task['task']}",
                                f"Final reminder.\nDeadline: {deadline}",
                                jira_ticket_url=task.get("jira_ticket_url")
                            )
                            self.sent.add(key)

            except Exception as e:
                print("Error:", e)

    def _create_jira_and_send_email(self, task, email, subject, body, deadline):
        """
        Create a Jira ticket and send email notification
        """
        
        jira_ticket = create_jira_ticket(
            task_name=task["task"],
            assignee="lahari.vundavalli@gmail.com",
            deadline=deadline.strftime("%Y-%m-%d"),
            email_body=body
        )

        if jira_ticket:
            self.graph.store_jira_ticket(
                task_id=task["task_id"],
                jira_ticket_key=jira_ticket["key"],
                jira_ticket_url=jira_ticket["url"]
            )

            send_email(
                to_email=email,
                subject=subject,
                body=body,
                jira_ticket_url=jira_ticket["url"]
            )

            print(f"🎟️ Jira ticket {jira_ticket['key']} created for task: {task['task']}")
        else:
            send_email(
                to_email=email,
                subject=subject,
                body=f"{body}\n\n⚠️ Failed to create Jira ticket at this time."
            )

    def run_loop(self):

        print("🚀 Reminder Agent Started...")

        while True:
            self.check_and_send()
            time.sleep(60)