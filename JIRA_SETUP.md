# Jira Integration Setup Guide

## Overview
The system now creates Jira tickets when emails are sent for pending tasks. The task status automatically changes from "pending" to "complete" when the developer closes the corresponding Jira ticket.

## Features

### 1. **Automatic Jira Ticket Creation**
- When a reminder email is sent for a task, a Jira ticket is automatically created
- The ticket is assigned to the developer
- Deadline is set based on the task deadline

### 2. **Automatic Status Tracking**
- Two methods to track ticket closure:
  - **Webhook (Real-time)**: Jira sends immediate notifications when tickets are closed
  - **Polling (Fallback)**: Monitor agent checks every 5 minutes for closed tickets

### 3. **Status Lifecycle**
- Task created: `pending`
- Email sent: Jira ticket created
- Developer closes Jira ticket: Task status changes to `complete`

## Setup Instructions

### Step 1: Get Jira API Credentials

1. Go to your Jira instance
2. Navigate to your profile → Account settings → Security → Create and manage API tokens
3. Click "Create API token"
4. Copy the token (you'll only see it once)
5. Note your email associated with the Jira account

### Step 2: Update Configuration

Edit the following files with your Jira details:

#### `app/utils/email_sender.py`
```python
JIRA_CONFIG = {
    "jira_url": "https://your-jira-instance.atlassian.net",  # Update this
    "email": "your-email@example.com",                        # Your Jira email
    "api_token": "your-api-token",                            # Your API token
    "project_key": "TASK",                                    # Your project key
}
```

#### `app/main.py`
```python
jira_monitor = JiraMonitorAgent(
    jira_url="https://your-jira-instance.atlassian.net",     # Update this
    email="your-email@example.com",                           # Your Jira email
    api_token="your-api-token"                               # Your API token
)
```

### Step 3: Find Your Jira Project Key

1. In your Jira instance, go to Project settings
2. Look for "Project key" (e.g., "TASK", "DEV", "PROJ")
3. Update `project_key` in `app/utils/email_sender.py`

### Step 4 (Optional): Set Up Jira Webhooks

For real-time updates, configure Jira webhooks:

1. In Jira, go to Administration → System → Webhooks
2. Click "Create a Webhook"
3. Set the following:
   - **Name**: `AI Meeting Agent - Task Monitor`
   - **URL**: `http://your-app-url/webhooks/jira/ticket-updated`
   - **Events**: Select "Issue Updated"
   - **Issue Type Filter**: Task
4. Click Save

Your app URL must be accessible from Jira servers. For local testing, use a tunneling service like ngrok.

### Step 5: Test the Integration

1. Start your FastAPI application
2. Upload a meeting audio file
3. Wait for a reminder email to be sent
4. Check Jira for a newly created ticket (it will have the task name as summary)
5. Assign the ticket to the developer if not auto-assigned
6. Close/Resolve the ticket
7. Check the database to verify the task status changed to "complete"

## File Structure

```
app/
├── integrations/
│   └── jira_client.py              # Jira API client
├── agents/
│   ├── reminder_agent.py           # Updated to create Jira tickets
│   └── jira_monitor_agent.py       # NEW - Monitors ticket closure
├── api/
│   ├── task_routes.py              # Existing task routes
│   ├── admin_routes.py             # Existing admin routes
│   └── jira_webhooks.py            # NEW - Webhook endpoints
├── utils/
│   └── email_sender.py             # Updated with Jira integration
├── knowledge_graph/
│   └── neo4j_client.py             # Updated with task status methods
└── main.py                         # Updated to start Jira monitor
```

## API Endpoints

### Jira Webhooks

#### POST `/webhooks/jira/ticket-updated`
Receives Jira ticket update events and updates task status.

**Jira Webhook Payload Format:**
```json
{
    "webhookEvent": "jira:issue_updated",
    "issue": {
        "key": "TASK-123",
        "fields": {
            "status": {"name": "Done"}
        }
    }
}
```

#### POST `/webhooks/jira/ticket-created`
Receives Jira ticket creation events (informational).

## Database Schema Changes

The Task node now includes:
- `jira_ticket_key`: The Jira ticket key (e.g., "TASK-123")
- `jira_ticket_url`: URL to the Jira ticket

## Monitoring

### Logs to Watch

1. **Email Creation**: `📧 Sent to {email}`
2. **Jira Ticket Creation**: `🎟️ Jira ticket {key} created for task`
3. **Status Updates**: `✅ Task '{task_name}' marked as complete`
4. **Webhook Events**: `🔔 Jira Webhook Event: {event}`

### Debugging

Enable debug logging by checking:
1. Console output for agent logs
2. Jira ticket activity log
3. Neo4j database for task status values

## Troubleshooting

### Jira Connection Failed
- Verify URL format (should start with https://)
- Check email and API token are correct
- Ensure API token has permission to create issues

### Tickets Not Being Created
- Verify `project_key` is correct
- Check if project exists in Jira
- Review console logs for error messages

### Webhook Not Receiving Events
- Verify webhook URL is publicly accessible (use ngrok for testing)
- Check webhook configuration in Jira
- Verify POST endpoint returns 2xx status code

### Task Status Not Updating
- Check if Jira ticket key is stored in database
- Verify ticket status name matches "Done", "Closed", "Resolved", or "Completed"
- Check Jira Monitor Agent logs for errors

## Security Notes

⚠️ **API Token Security**: Never commit API tokens to version control. Use environment variables:

```python
import os

JIRA_CONFIG = {
    "jira_url": os.getenv("JIRA_URL", "https://your-jira-instance.atlassian.net"),
    "email": os.getenv("JIRA_EMAIL", "your-email@example.com"),
    "api_token": os.getenv("JIRA_API_TOKEN", "your-api-token"),
    "project_key": os.getenv("JIRA_PROJECT_KEY", "TASK"),
}
```

## Future Enhancements

1. Support multiple Jira instances
2. Custom Jira field mapping
3. Automatic assignee resolution from developer profile
4. Webhook signature validation
5. Retry logic for failed ticket creations
