# Testing Guide - Jira Integration

## End-to-End Testing Workflow

This guide walks you through testing the entire Jira integration from meeting upload to task completion.

---

## Prerequisites

✅ Application running: `uvicorn app.main:app --reload`
✅ Jira credentials configured in code
✅ Neo4j database running
✅ Email configured
✅ Dependencies installed: `pip install requests`

---

## Test 1: Verify System Startup

### Check Application Health

```bash
curl http://localhost:8000/
```

**Expected Response:**
```json
{"status": "AI Meeting Agent Running"}
```

### Check FastAPI Docs

```
Open in browser: http://localhost:8000/docs
```

**Expected**: Interactive API documentation visible

### Check Console Logs

**Expected output:**
```
🚀 Starting Reminder Agent...
🚀 Starting Jira Monitor Agent...
   Will check for closed tickets every 300 seconds
```

---

## Test 2: Create Tasks from Meeting

### Upload a Test Audio File

```bash
curl -X POST -F "file=@test_meeting.mp3" http://localhost:8000/upload
```

**Expected Response:**
```json
{
    "transcript": "The meeting transcript...",
    "tasks": [
        {
            "task": "Fix login bug",
            "owner": "john_doe",
            "deadline": "2026-05-10"
        }
    ]
}
```

### Verify in Neo4j

Connect to Neo4j and run:
```cypher
MATCH (t:Task) RETURN t
```

**Expected**:
- Task nodes created
- Status = "pending"
- jira_ticket_key = null (not created yet)

---

## Test 3: Trigger Reminder Email

### Manual Option: Adjust Deadline

Modify a task deadline to tomorrow (will trigger 2-day reminder):

```cypher
MATCH (t:Task {name: "Fix login bug"})
SET t.deadline = "2026-05-05"  # Tomorrow
```

### Wait for Reminder

Wait for the reminder agent to send email.

**Expected Console Output:**
```
📧 Sent to lahari.vundavalli@gmail.com
🎟️ Jira ticket TASK-123 created for task: Fix login bug
```

---

## Test 4: Verify Jira Ticket Created

### Check Jira

1. Log into Jira
2. Navigate to your project
3. Look for newly created ticket
4. Verify:
   - Summary = "Fix login bug"
   - Assigned to: Correct developer
   - Due date: 2026-05-05

**Expected Ticket Details:**
```
Key: TASK-123
Summary: Fix login bug
Assignee: john_doe
Due Date: 2026-05-05
Status: To Do
Description: [Email body content]
```

### Check Neo4j Updated

```cypher
MATCH (t:Task {name: "Fix login bug"})
RETURN t.jira_ticket_key, t.jira_ticket_url
```

**Expected**:
- jira_ticket_key = "TASK-123"
- jira_ticket_url = "https://your-instance.atlassian.net/browse/TASK-123"

---

## Test 5: Verify Webhook Endpoint

### Test Webhook Manually

```bash
curl -X POST http://localhost:8000/webhooks/jira/ticket-updated \
  -H "Content-Type: application/json" \
  -d '{
    "webhookEvent": "jira:issue_updated",
    "issue": {
      "key": "TASK-123",
      "fields": {
        "status": {"name": "Done"}
      }
    }
  }'
```

**Expected Response:**
```json
{
    "status": "success",
    "message": "Task 'Fix login bug' updated to complete",
    "task_id": "fix_login_bug_john_doe_...",
    "jira_ticket": "TASK-123"
}
```

### Check Console

**Expected**:
```
🔔 Jira Webhook Event: jira:issue_updated | Ticket: TASK-123 | Status: Done
✅ Task 'Fix login bug' marked as complete (Jira ticket TASK-123 closed)
```

---

## Test 6: Verify Database Status Update

### Query Updated Task

```cypher
MATCH (t:Task {name: "Fix login bug"})
RETURN t.status
```

**Expected**: `status = "complete"`

### Verify Other Tasks Unchanged

```cypher
MATCH (t:Task)
WHERE t.status = "pending"
RETURN t.name, t.status
```

**Expected**: Other tasks still "pending"

---

## Test 7: Full End-to-End Flow (Without Webhook)

If not using webhooks, verify polling works:

### 1. Manually close ticket in Jira
- Open TASK-123 in Jira
- Click "Done" or "Resolved" button
- Verify status changed to "Done"

### 2. Wait for polling (up to 5 minutes)

Watch console for:
```
📋 Task 'Fix login bug' - Jira ticket TASK-123 status: Done
✅ Task 'Fix login bug' marked as complete (Jira ticket TASK-123 closed)
```

### 3. Verify status in Neo4j

```cypher
MATCH (t:Task {jira_ticket_key: "TASK-123"})
RETURN t.status
```

**Expected**: `"complete"`

---

## Test 8: Multiple Tasks Workflow

### Upload Multiple Tasks

Create a meeting with 3 tasks:
```
Task 1: Fix login bug - john_doe - 2026-05-05
Task 2: Update API - jane_smith - 2026-05-06
Task 3: Write docs - bob_jones - 2026-05-07
```

### Verify All Tasks Created

```cypher
MATCH (t:Task) RETURN count(t) as count
```

**Expected**: 3 tasks

### Trigger Reminders

Wait for reminders (or adjust deadlines to today).

### Verify All Tickets Created

Check Jira: Should have 3 new tickets (TASK-123, TASK-124, TASK-125)

Check Neo4j:
```cypher
MATCH (t:Task) RETURN t.name, t.jira_ticket_key
```

**Expected**: All have jira_ticket_key values

### Close Some Tickets

1. Close TASK-123 in Jira
2. Wait 5 minutes (or test webhook)
3. Verify only task 1 status changed to "complete"

---

## Test 9: Edge Cases

### Test 9a: Ticket Not Found

Send webhook for non-existent ticket:
```bash
curl -X POST http://localhost:8000/webhooks/jira/ticket-updated \
  -H "Content-Type: application/json" \
  -d '{
    "webhookEvent": "jira:issue_updated",
    "issue": {
      "key": "TASK-999",
      "fields": {"status": {"name": "Done"}}
    }
  }'
```

**Expected**:
```json
{"status": "warning", "message": "No task found for Jira ticket TASK-999"}
```

**Console**: ⚠️ message

### Test 9b: Ticket Not Closed

Send webhook with "In Progress" status:
```bash
curl -X POST http://localhost:8000/webhooks/jira/ticket-updated \
  -H "Content-Type: application/json" \
  -d '{
    "webhookEvent": "jira:issue_updated",
    "issue": {
      "key": "TASK-123",
      "fields": {"status": {"name": "In Progress"}}
    }
  }'
```

**Expected**:
```json
{"status": "info", "message": "Ticket status updated to In Progress"}
```

**Console**: ℹ️ message

**Database**: Task status remains "pending"

### Test 9c: Jira Connection Failed

Modify JIRA_CONFIG with wrong URL and restart. Try sending email reminder.

**Expected Console**:
```
❌ Error creating Jira ticket: [error details]
```

**Email**: Still sent
**Database**: Task remains pending, no jira_ticket_key

---

## Test 10: Stress Test (Optional)

### Create Many Tasks

Upload 10 different meetings with 5 tasks each (50 tasks total).

### Verify System Handles Load

1. Check console for errors
2. Query Neo4j: `MATCH (t:Task) RETURN count(t)`
3. Manually close 10 tickets
4. Verify all 10 get status update

---

## Performance Benchmarks

| Operation | Expected Time | Tolerance |
|-----------|--------------|-----------|
| Task extraction | < 5s | ±1s |
| Email send | < 2s | ±0.5s |
| Jira ticket creation | < 3s | ±1s |
| Webhook delivery | < 1s | ±0.5s |
| Polling cycle | < 10s | ±2s |
| Database update | < 0.5s | ±0.2s |

---

## Debugging Checklist

If tests fail, check:

```
□ Is application running? (http://localhost:8000/)
□ Is Neo4j running? (neo4j://localhost:7687)
□ Is email configured? (Check email_sender.py)
□ Is Jira URL correct? (No trailing slash)
□ Is Jira token valid? (Not expired)
□ Is project key correct? (Check Jira)
□ Are dependencies installed? (pip list | grep requests)
□ Are console logs visible? (Check terminal output)
□ Is firewall blocking Jira? (Try curl to Jira URL)
□ Is webhook URL accessible? (Test with ngrok if local)
```

---

## Test Log Template

Use this to track your testing:

```markdown
# Jira Integration Test Run - [DATE]

## System Setup
- [ ] Application running
- [ ] Neo4j connected
- [ ] Jira credentials valid
- [ ] Email configured

## Test Results
- [ ] Test 1: System startup ✓
- [ ] Test 2: Task creation ✓
- [ ] Test 3: Email reminder ✓
- [ ] Test 4: Jira ticket created ✓
- [ ] Test 5: Webhook endpoint ✓
- [ ] Test 6: Database updated ✓
- [ ] Test 7: Polling works ✓
- [ ] Test 8: Multiple tasks ✓
- [ ] Test 9: Edge cases ✓

## Issues Found
- [Issue 1]: [Description] [Status]
- [Issue 2]: [Description] [Status]

## Notes
[Any additional observations]

## Sign-off
Tested by: [Name]
Date: [Date]
Status: [PASSED/FAILED]
```

---

## Continuous Testing

### Automated Test File (Optional)

Create `tests/test_jira_integration.py`:

```python
import pytest
from app.integrations.jira_client import JiraClient
from app.utils.email_sender import create_jira_ticket

def test_jira_connection():
    jira = JiraClient(
        jira_url="https://...",
        email="...",
        api_token="..."
    )
    assert jira is not None

def test_ticket_creation():
    ticket = create_jira_ticket(
        task_name="Test Task",
        assignee="test@example.com"
    )
    assert ticket is not None
    assert "key" in ticket
```

Run tests:
```bash
pytest tests/test_jira_integration.py -v
```

---

## Quick Test Commands

```bash
# 1. Check system health
curl http://localhost:8000/

# 2. Test webhook endpoint
curl -X POST http://localhost:8000/webhooks/jira/ticket-updated \
  -H "Content-Type: application/json" \
  -d '{"webhookEvent":"jira:issue_updated","issue":{"key":"TASK-1","fields":{"status":{"name":"Done"}}}}'

# 3. Check Neo4j tasks
docker exec neo4j cypher-shell -u neo4j -p 12345678 "MATCH (t:Task) RETURN count(t)"

# 4. View application logs
tail -f logs/app.log
```

---

## Report Issues

If you find issues, document:
1. What step failed
2. Error message (from console/logs)
3. Expected vs actual behavior
4. System state (tasks created, tickets, etc.)
5. Configuration used

Example:
```
Issue: Jira ticket not created when email sent
Expected: Ticket key stored in database
Actual: jira_ticket_key = null
Error: "401 Unauthorized"
Config: JIRA_URL = https://wrong-url.atlassian.net
Fix: Corrected URL
```
