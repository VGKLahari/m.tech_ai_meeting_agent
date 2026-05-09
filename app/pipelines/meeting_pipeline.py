from app.speech.whisper_transcriber import WhisperTranscriber
from app.nlp.task_extractor import TaskExtractor
from app.knowledge_graph.neo4j_client import Neo4jClient
from app.utils.date_parser import parse_deadline
from app.utils.email_sender import create_jira_ticket, send_email


class MeetingPipeline:

    def __init__(self):
        self.transcriber = WhisperTranscriber()
        self.extractor = TaskExtractor()
        self.graph = Neo4jClient()   # initialize Neo4j connection

    def process_meeting(self, audio_path: str):

        transcript = self.transcriber.transcribe(audio_path)
        print("TRANSCRIPT:", transcript)

        tasks = self.extractor.extract_tasks(transcript)
        print("TASKS:", tasks)

        meeting_id = audio_path  # simple unique id

        for t in tasks:
            parsed_date = parse_deadline(t.deadline)

            self.graph.store_task(
                meeting_id,
                t.task,
                t.owner,
                parsed_date,
                t.deadline
            )

            jira_ticket = create_jira_ticket(
                task_name=t.task,
                assignee="lahari.vundavalli@gmail.com",
                deadline=parsed_date,
                email_body=f"Task created from meeting {meeting_id}: {t.task}\nDeadline: {parsed_date}"
            )

            if jira_ticket:
                task_id = f"{t.task}_{t.owner}_{meeting_id}"
                self.graph.store_jira_ticket(
                    task_id=task_id,
                    jira_ticket_key=jira_ticket["key"],
                    jira_ticket_url=jira_ticket["url"]
                )

                send_email(
                    "lahari.vundavalli@gmail.com",
                    f"New Jira created: {t.task}",
                    f"A new task was created and assigned in Jira.\n\nTask: {t.task}\nDeadline: {parsed_date}",
                    jira_ticket_url=jira_ticket["url"]
                )

                send_email(
                    to_email="lahari.vundavalli@gmail.com",
                    subject=f"New task assigned: {t.task}",
                    body=f"You have been assigned a new task:\n\nTask: {t.task}\nDeadline: {parsed_date}",
                    jira_ticket_url=jira_ticket["url"]
                )

                print(f"🎟️ Jira ticket {jira_ticket['key']} created for task: {t.task}")
            else:
                print(f"⚠️ Failed to create Jira ticket for task: {t.task}")

            # Optional: Link similar tasks from same meeting
            self.graph.link_similar_tasks(t.task, meeting_id)

        return {
            "transcript": transcript,
            "tasks": tasks
        }