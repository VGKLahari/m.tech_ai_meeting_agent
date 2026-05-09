import os
import smtplib
from email.mime.text import MIMEText
from typing import Optional, Dict
from app.integrations.jira_client import JiraClient

EMAIL = os.getenv("EMAIL_SENDER", "your-email@example.com")
PASSWORD = os.getenv("EMAIL_PASSWORD", "your-email-password")
NOTIFICATION_EMAIL = os.getenv("NOTIFICATION_EMAIL", "notify@example.com")

# Jira configuration - use environment variables for secret values
JIRA_CONFIG = {
    "jira_url": os.getenv("JIRA_URL", "https://your-jira-instance.atlassian.net"),
    "email": os.getenv("JIRA_EMAIL", "your-email@example.com"),
    "api_token": os.getenv("JIRA_API_TOKEN", "your-api-token"),
    "project_key": os.getenv("JIRA_PROJECT_KEY", "KAN"),
}


def send_email(to_email, subject, body, task_name: Optional[str] = None, 
               assignee: Optional[str] = None, deadline: Optional[str] = None,
               jira_ticket_url: Optional[str] = None) -> Optional[Dict]:
    """
    Send email and optionally create a Jira ticket
    
    Args:
        to_email: Recipient email
        subject: Email subject
        body: Email body
        task_name: Task name (for Jira ticket creation)
        assignee: Developer email to assign ticket to
        deadline: Task deadline in YYYY-MM-DD format
        jira_ticket_url: Jira ticket URL to include in the email body
        
    Returns:
        Dict with Jira ticket info if created, None otherwise
    """

    if jira_ticket_url:
        if body:
            body = f"{body}\n\nJira ticket: {jira_ticket_url}"
        else:
            body = f"Jira ticket: {jira_ticket_url}"

    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = EMAIL
    msg["To"] = NOTIFICATION_EMAIL

    jira_ticket = None
    
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(EMAIL, PASSWORD)
            server.send_message(msg)

        print(f"📧 Sent to {to_email}")
        
        # Create Jira ticket if task details provided
        if task_name and assignee:
            jira_ticket = create_jira_ticket(
                task_name=task_name,
                assignee=assignee,
                deadline=deadline,
                email_body=body
            )

    except Exception as e:
        print("❌ Email Error:", e)
    
    return jira_ticket


def create_jira_ticket(
    task_name: str,
    assignee: str,
    deadline: Optional[str] = None,
    email_body: str = ""
) -> Optional[Dict]:
    """
    Create a Jira ticket for a task
    
    Args:
        task_name: Name of the task
        assignee: Developer email to assign to
        deadline: Task deadline
        email_body: Email body for ticket description
        
    Returns:
        Dict with ticket info (key, id, url) or None if failed
    """
    
    try:
        jira = JiraClient(
            jira_url=JIRA_CONFIG["jira_url"],
            email=JIRA_CONFIG["email"],
            api_token=JIRA_CONFIG["api_token"]
        )
        
        ticket = jira.create_ticket(
            project_key=JIRA_CONFIG["project_key"],
            issue_type="Task",
            summary=task_name,
            description=email_body,
            assignee=assignee,
            deadline=deadline
        )
        
        return ticket
        
    except Exception as e:
        print(f"❌ Error creating Jira ticket: {e}")
        return None