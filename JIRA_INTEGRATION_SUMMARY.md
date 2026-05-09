# Jira Integration - Implementation Summary

## What Was Added

Your AI Meeting Agent now has full Jira integration that automatically manages task lifecycle based on ticket status.

## Workflow Overview

```
1. Meeting Uploaded
   ↓
2. Tasks Extracted & Stored (status: "pending")
   ↓
3. Reminder Email Scheduled
   ↓
4. Deadline Approaches → Email Sent → Jira Ticket Created (Assigned to Developer)
   ↓
5. Developer Works on Task
   ↓
6. Developer Closes/Resolves Jira Ticket
   ↓
7. Status Automatically Updates: "pending" → "complete"
```

## New Components

### 1. **Jira Client Module** (`app/integrations/jira_client.py`)
- Handles all Jira API communication
- Creates tickets
- Checks ticket status
- Monitors for closed tickets

**Key Methods:**
- `create_ticket()` - Creates a new Jira ticket
- `get_ticket_status()` - Gets current ticket status
- `is_ticket_closed()` - Checks if ticket is closed
- `transition_ticket()` - Changes ticket status

### 2. **Updated Email Sender** (`app/utils/email_sender.py`)
- Now accepts task details (task_name, assignee, deadline)
- Creates Jira ticket when sending reminder email
- Returns ticket information for storage

**New Parameters:**
- `task_name` - Name of the task (becomes Jira ticket summary)
- `assignee` - Developer email to assign ticket to
- `deadline` - Task deadline for ticket due date

### 3. **Jira Monitor Agent** (`app/agents/jira_monitor_agent.py`) - NEW
- Runs continuously in background
- Polls Jira every 5 minutes for closed tickets
- Updates task status when tickets are closed
- Provides fallback to webhook mechanism

**Features:**
- Real-time monitoring of task-associated tickets
- Automatic status sync

### 4. **Jira Webhooks API** (`app/api/jira_webhooks.py`) - NEW
- Receives real-time updates from Jira
- Updates task status immediately when ticket is closed
- Two endpoints:
  - `POST /webhooks/jira/ticket-updated` - Main ticket update handler
  - `POST /webhooks/jira/ticket-created` - Ticket creation events (informational)

### 5. **Enhanced Reminder Agent** (`app/agents/reminder_agent.py`)
- Now creates Jira tickets on first reminder
- Tracks which tickets were already created
- Stores ticket key in database

### 6. **Enhanced Neo4j Client** (`app/knowledge_graph/neo4j_client.py`)
- New methods for Jira integration:
  - `store_jira_ticket()` - Store ticket info with task
  - `update_task_status()` - Change task status
  - `get_task_by_jira_ticket()` - Find task by ticket key
  - Modified `get_tasks()` to include jira_ticket_key field

### 7. **Updated Main App** (`app/main.py`)
- Registers Jira webhook routes
- Starts Jira Monitor Agent on startup
- Configures agent with Jira credentials

## Configuration Required

### Minimal Setup (5 minutes)

1. **Get Jira API Token**
   - Go to Jira → Profile → Account Settings → Security
   - Create API token

2. **Update Configuration**
   - Edit `app/utils/email_sender.py` - Update `JIRA_CONFIG`
   - Edit `app/main.py` - Update `JiraMonitorAgent` initialization

3. **Install Dependencies**
   ```bash
   pip install -r REQUIREMENTS_JIRA.txt
   ```

### Full Setup with Webhooks (10 minutes)

Follow the detailed instructions in `JIRA_SETUP.md`

## Key Features

✅ **Automatic Ticket Creation**
- Tickets created automatically when reminders are sent
- Assigned to the developer
- Deadline automatically set

✅ **Dual Status Update Methods**
- **Real-time Webhooks** - Immediate updates when ticket closed
- **Polling Fallback** - Checks every 5 minutes (doesn't require webhook setup)

✅ **Database Integration**
- Ticket keys stored in Neo4j
- Task status automatically synced
- Full audit trail available

✅ **Error Handling**
- Graceful failures if Jira is unreachable
- Retry logic for API calls
- Comprehensive logging

## Data Flow

### When Email is Sent:
```
ReminderAgent.check_and_send()
  ↓
send_email() with task details
  ↓
create_jira_ticket() → Jira API
  ↓
Jira returns ticket key
  ↓
store_jira_ticket() → Neo4j Database
```

### When Ticket is Closed (Webhook):
```
Jira Webhook Event
  ↓
/webhooks/jira/ticket-updated endpoint
  ↓
get_task_by_jira_ticket() → Find task in Neo4j
  ↓
update_task_status("complete") → Neo4j
```

### When Ticket is Closed (Polling):
```
JiraMonitorAgent.run_loop() [Every 5 minutes]
  ↓
get_tasks_with_jira_tickets() → Neo4j
  ↓
is_ticket_closed() → Jira API
  ↓
update_task_status("complete") → Neo4j
```

## Database Schema

### Task Node (Updated)
```cypher
MATCH (t:Task)
{
  id: "task_name_owner_meeting_id",
  name: "Task Name",
  deadline: "2026-05-10",
  status: "pending|complete|in-progress",
  owner: "developer_name",
  jira_ticket_key: "TASK-123",           // NEW
  jira_ticket_url: "https://..."         // NEW
}
```

## Testing the Integration

### Manual Test Flow:

1. **Start Application**
   ```bash
   uvicorn app.main:app --reload
   ```

2. **Upload Meeting**
   - POST `/upload` with audio file
   - Verify tasks created in Neo4j

3. **Wait for Reminder**
   - Check console for "Jira ticket created" message
   - Verify ticket appears in Jira

4. **Close Jira Ticket**
   - Go to Jira ticket created for the task
   - Change status to "Done" or "Closed"

5. **Verify Status Update**
   - Wait up to 5 minutes (or seconds if webhook enabled)
   - Check Neo4j: Task status should be "complete"
   - Console should show "✅ Task marked as complete"

## Monitoring

### Logs to Watch

```
📧 Sent to user@example.com                              # Email sent
🎟️ Jira ticket TASK-123 created for task: ...           # Ticket created
✅ Task 'xxx' marked as complete (Jira ticket TASK-123) # Status updated
🔔 Jira Webhook Event: jira:issue_updated               # Webhook received
```

## Environment Variables (Recommended)

For production, use environment variables instead of hardcoding:

```bash
# .env or environment
JIRA_URL=https://your-instance.atlassian.net
JIRA_EMAIL=your-email@example.com
JIRA_API_TOKEN=your-secure-token
JIRA_PROJECT_KEY=TASK
```

## Troubleshooting

### "Jira ticket creation failed"
- Verify API token is correct
- Check Jira URL format (must include https://)
- Ensure project key exists in Jira
- Check network connectivity to Jira

### "Task status not updating"
- Verify ticket key was stored in database
- Check if ticket status name matches closed statuses
- Review console logs for errors
- Try closing and reopening ticket

### "Webhook not triggering"
- Verify URL is publicly accessible (use ngrok for testing)
- Check webhook is enabled in Jira admin
- Verify POST returns 2xx status code
- Check Jira webhook event log

## Performance Considerations

- **Jira Monitor Polling**: Every 5 minutes - adjust `check_interval` in main.py if needed
- **Webhook**: Real-time, no polling overhead
- **Database Queries**: Indexed by status and jira_ticket_key for efficiency
- **API Rate Limiting**: Jira has rate limits; monitor if many concurrent tasks

## Security

⚠️ **Never commit API tokens to version control!**

Use environment variables or secure configuration management:
- AWS Secrets Manager
- HashiCorp Vault
- GitHub Secrets
- .env files (added to .gitignore)

## Next Steps

1. Install dependencies: `pip install -r REQUIREMENTS_JIRA.txt`
2. Follow JIRA_SETUP.md for configuration
3. Test the integration manually
4. (Optional) Set up webhooks for real-time updates
5. Deploy to production

## Support

For issues or questions:
1. Check JIRA_SETUP.md for configuration help
2. Review console logs for error messages
3. Verify Jira API credentials are correct
4. Check Neo4j database for task/ticket data
