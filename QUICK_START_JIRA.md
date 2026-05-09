# Jira Integration - Quick Start Guide

## 60-Second Setup

### 1. Get Jira API Token (2 min)
```
Jira → Profile → Account Settings → Security → Create API Token
Copy the token
```

### 2. Update Configuration (1 min)

**File: `app/utils/email_sender.py`**
```python
JIRA_CONFIG = {
    "jira_url": "https://your-instance.atlassian.net",
    "email": "your-email@example.com",
    "api_token": "paste-token-here",
    "project_key": "TASK",  # Change if needed
}
```

**File: `app/main.py`**
```python
jira_monitor = JiraMonitorAgent(
    jira_url="https://your-instance.atlassian.net",
    email="your-email@example.com",
    api_token="paste-token-here"
)
```

### 3. Install Dependencies (1 min)
```bash
pip install requests
```

### 4. Run and Test (1 min)
```bash
python -m uvicorn app.main:app --reload
```

**Done!** 🎉

## How It Works (Visual)

```
Meeting → Tasks Created (pending)
    ↓
Reminder Time → Email + Jira Ticket Created
    ↓
Developer Works & Closes Jira Ticket
    ↓
System Auto-Updates Status → Complete ✓
```

## Workflow States

| State | What Happens | Duration |
|-------|--------------|----------|
| `pending` | Task created, waiting for email | Initial state |
| Email sent | Jira ticket created automatically | Day 2-1 before deadline |
| Ticket assigned | Developer receives ticket | Immediately |
| Developer works | Ticket in "In Progress" | Variable |
| Ticket closed | Status updates to `complete` | Real-time (webhook) or ≤5 min (polling) |

## Commands

### Check if system is running
```bash
curl http://localhost:8000/
```

### Upload meeting
```bash
curl -X POST -F "file=@meeting.mp3" http://localhost:8000/upload
```

### Monitor logs
```bash
# Watch for these messages:
# 📧 Email sent
# 🎟️ Jira ticket created
# ✅ Task marked complete
```

## Expected Console Output

When everything works:
```
🚀 Starting Reminder Agent...
🚀 Starting Jira Monitor Agent...

📧 Sent to user@example.com
🎟️ Jira ticket TASK-123 created for task: "Fix login bug"

[Later when ticket closed...]
✅ Task 'Fix login bug' marked as complete (Jira ticket TASK-123 closed)
```

## Common Issues & Fixes

### ❌ "ConnectionRefusedError" 
**Problem**: Can't connect to Jira

**Fix**: Check Jira URL is correct (no trailing slash):
```
✗ https://your-instance.atlassian.net/
✓ https://your-instance.atlassian.net
```

### ❌ "401 Unauthorized"
**Problem**: Wrong credentials

**Fix**: Verify:
- Email matches Jira account email
- API token is not expired
- Token was copied completely

### ❌ "Ticket not updating to complete"
**Problem**: Status stays pending

**Fix**: 
1. Verify ticket actually closed (check Jira manually)
2. Wait 5 minutes for polling check
3. Check console for errors

### ❌ "jira_ticket_key not in database"
**Problem**: Ticket key not storing

**Fix**:
- Restart application
- Upload a new meeting
- Wait for next reminder

## Database Queries

### Check all pending tasks with Jira tickets
```cypher
MATCH (t:Task)
WHERE t.status = "pending" AND t.jira_ticket_key IS NOT NULL
RETURN t.name, t.jira_ticket_key, t.deadline
```

### Check completed tasks
```cypher
MATCH (t:Task)
WHERE t.status = "complete"
RETURN t.name, t.jira_ticket_key, t.owner
```

### Check task with specific ticket
```cypher
MATCH (t:Task {jira_ticket_key: "TASK-123"})
RETURN t.name, t.status, t.owner
```

## Production Checklist

- [ ] Use environment variables for credentials (not hardcoded)
- [ ] Set up Jira webhooks for real-time updates
- [ ] Test with actual Jira project
- [ ] Verify network access to Jira from server
- [ ] Set up logging to file
- [ ] Monitor disk space for logs
- [ ] Configure proper error alerts
- [ ] Document Jira project setup

## Environment Variables (Recommended)

```bash
# .env file
JIRA_URL=https://your-instance.atlassian.net
JIRA_EMAIL=your-email@example.com
JIRA_API_TOKEN=your-api-token
JIRA_PROJECT_KEY=TASK
```

Then use in code:
```python
import os

JIRA_CONFIG = {
    "jira_url": os.getenv("JIRA_URL"),
    "email": os.getenv("JIRA_EMAIL"),
    "api_token": os.getenv("JIRA_API_TOKEN"),
    "project_key": os.getenv("JIRA_PROJECT_KEY"),
}
```

## Advanced: Custom Ticket Fields

To add custom fields to Jira tickets, modify `create_ticket()` in `app/integrations/jira_client.py`:

```python
payload["fields"]["customfield_10000"] = "custom value"
```

Get field IDs from Jira admin panel.

## Advanced: Multiple Jira Projects

Create multiple configs:
```python
JIRA_PROJECTS = {
    "backend": {
        "project_key": "BACKEND",
        "jira_url": "https://instance1.atlassian.net"
    },
    "frontend": {
        "project_key": "FRONTEND", 
        "jira_url": "https://instance2.atlassian.net"
    }
}
```

Pass to `send_email()` based on task type.

## Need Help?

1. Read `JIRA_SETUP.md` for detailed setup
2. Check `JIRA_INTEGRATION_SUMMARY.md` for architecture
3. Review logs in application console
4. Verify Jira connectivity: `curl https://your-instance.atlassian.net`

---

**Created**: May 2026
**Last Updated**: May 2026
