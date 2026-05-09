# API Endpoints - Jira Integration

## Overview
New endpoints for Jira webhook integration and status tracking.

---

## Webhook Endpoints

### POST `/webhooks/jira/ticket-updated`

**Purpose**: Receive real-time updates when Jira tickets change status

**Setup in Jira**: 
- Administration → System → Webhooks
- Create Webhook pointing to: `http://your-app-url/webhooks/jira/ticket-updated`
- Select event: "Issue Updated"

**Request Body** (from Jira):
```json
{
    "webhookEvent": "jira:issue_updated",
    "issue": {
        "key": "TASK-123",
        "fields": {
            "status": {
                "name": "Done"
            }
        }
    }
}
```

**Response** (Success - Ticket Closed):
```json
{
    "status": "success",
    "message": "Task 'Fix login bug' updated to complete",
    "task_id": "task_name_owner_meeting_id",
    "jira_ticket": "TASK-123"
}
```

**Response** (Warning - No Task Found):
```json
{
    "status": "warning",
    "message": "No task found for Jira ticket TASK-123",
    "jira_ticket": "TASK-123"
}
```

**Response** (Info - Ticket Not Closed):
```json
{
    "status": "info",
    "message": "Ticket status updated to In Progress",
    "jira_ticket": "TASK-123",
    "status_name": "In Progress"
}
```

**Status Codes**:
- `200` - Webhook processed successfully
- `500` - Error processing webhook

---

### POST `/webhooks/jira/ticket-created`

**Purpose**: Receive notification when Jira tickets are created

**Setup in Jira**: 
- Administration → System → Webhooks
- Create Webhook pointing to: `http://your-app-url/webhooks/jira/ticket-created`
- Select event: "Issue Created"

**Request Body** (from Jira):
```json
{
    "webhookEvent": "jira:issue_created",
    "issue": {
        "key": "TASK-124",
        "fields": {
            "summary": "New task from meeting"
        }
    }
}
```

**Response**:
```json
{
    "status": "success",
    "message": "Ticket creation event received",
    "jira_ticket": "TASK-124"
}
```

---

## Supported Jira Ticket Statuses (for "complete" transition)

The task status will be updated to "complete" when the Jira ticket status changes to:
- `Done`
- `Closed`
- `Resolved`
- `Completed`

You can customize these in `app/api/jira_webhooks.py`:
```python
closed_statuses = ["Done", "Closed", "Resolved", "Completed"]
```

---

## Testing Webhooks Locally

### Option 1: Using ngrok (Recommended for development)

```bash
# Install ngrok: https://ngrok.com/download

# Start ngrok tunnel to your local app (running on port 8000)
ngrok http 8000

# Copy the ngrok URL: https://xxxxx.ngrok.io

# Use this URL in Jira webhook:
# https://xxxxx.ngrok.io/webhooks/jira/ticket-updated
```

### Option 2: Manual Testing with curl

```bash
# Test ticket-updated endpoint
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

---

## Integration with Existing API

### Existing Endpoint: `GET /tasks/{developer}`

Returns tasks by developer, now includes Jira ticket info:

```json
{
    "developer": "john_doe",
    "tasks": [
        {
            "task": "Fix login bug",
            "deadline": "2026-05-10",
            "status": "pending",
            "jira_ticket": "TASK-123"
        }
    ]
}
```

---

## Environment Handling

### For Docker/Production

Use environment variables in your `.env` file:

```env
JIRA_URL=https://your-instance.atlassian.net
JIRA_EMAIL=your-email@example.com
JIRA_API_TOKEN=your-api-token
JIRA_PROJECT_KEY=TASK
```

Access in code:
```python
import os

JIRA_CONFIG = {
    "jira_url": os.getenv("JIRA_URL", "https://your-jira-instance.atlassian.net"),
    "email": os.getenv("JIRA_EMAIL", "your-email@example.com"),
    "api_token": os.getenv("JIRA_API_TOKEN", "your-api-token"),
    "project_key": os.getenv("JIRA_PROJECT_KEY", "TASK"),
}
```

---

## Error Handling

### Common Error Responses

**Jira Connection Failed**:
```json
{
    "status": "error",
    "message": "Error processing webhook: Connection refused"
}
```

**Invalid Payload**:
```json
{
    "status": "error",
    "message": "Error processing webhook: JSON decode error"
}
```

**Missing Required Fields**:
```json
{
    "status": "error",
    "message": "Error processing webhook: KeyError 'issue'"
}
```

---

## Monitoring & Debugging

### Check if Webhook is Registered

In Jira:
1. Administration → System → Webhooks
2. Look for your webhook URLs
3. Click webhook to view recent event logs
4. Check for any failed deliveries

### Enable Debug Logging

Modify `app/api/jira_webhooks.py`:
```python
import logging

logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)

# Then use:
logger.debug(f"Received webhook: {payload}")
```

### Monitor via FastAPI Docs

Visit: `http://localhost:8000/docs`
- See all endpoints
- Try POST requests directly
- View response codes

---

## Security Considerations

### Webhook Signature Validation (Optional)

Jira can send HMAC signatures. To enable:

1. In Jira webhook settings, enable signature verification
2. Get the secret key
3. Add validation in code:

```python
import hmac
import hashlib

@router.post("/webhooks/jira/ticket-updated")
async def jira_ticket_updated(request: Request):
    body = await request.body()
    signature = request.headers.get("X-Atlassian-Webhook-Signature")
    
    # Validate signature
    expected_sig = hmac.new(
        secret_key.encode(),
        body,
        hashlib.sha256
    ).hexdigest()
    
    if signature != expected_sig:
        raise HTTPException(status_code=401, detail="Invalid signature")
```

### API Token Security

⚠️ **NEVER commit API tokens to git!**

Always use environment variables or secure vaults.

---

## FAQ

### Q: How long does it take for status to update?
**A**: With webhooks: instant (< 1 second). With polling: up to 5 minutes.

### Q: What if Jira is down?
**A**: Email reminders still work. Ticket creation will fail, but system continues. Try again when Jira is back.

### Q: Can I use custom Jira fields?
**A**: Yes, modify `create_ticket()` in `jira_client.py` to add custom fields.

### Q: What if Jira ticket key is not stored?
**A**: Check console for errors. Restart application and create a new reminder.

### Q: Can I change closed statuses?
**A**: Yes, update `closed_statuses` list in `jira_webhooks.py` and `jira_client.py`.

---

## Related Documentation

- Setup: See `JIRA_SETUP.md`
- Quick Start: See `QUICK_START_JIRA.md`
- Architecture: See `JIRA_INTEGRATION_SUMMARY.md`
