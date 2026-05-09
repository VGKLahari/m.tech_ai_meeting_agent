from fastapi import APIRouter, Request, HTTPException
from app.knowledge_graph.neo4j_client import Neo4jClient

router = APIRouter(prefix="/webhooks", tags=["webhooks"])
graph = Neo4jClient()


# Jira Webhook Handler for Ticket Updates
@router.post("/jira/ticket-updated")
async def jira_ticket_updated(request: Request):
    """
    Webhook endpoint for Jira ticket updates.
    Configure this URL in Jira: Administration > System > Webhooks
    
    Payload structure from Jira:
    {
        "webhookEvent": "jira:issue_updated",
        "issue": {
            "key": "TASK-123",
            "fields": {
                "status": {"name": "Done"}
            }
        }
    }
    """
    
    try:
        payload = await request.json()
        
        webhook_event = payload.get("webhookEvent")
        issue = payload.get("issue", {})
        issue_key = issue.get("key")
        status = issue.get("fields", {}).get("status", {}).get("name")
        
        print(f"🔔 Jira Webhook Event: {webhook_event} | Ticket: {issue_key} | Status: {status}")
        
        # Check if ticket is closed
        closed_statuses = ["Done", "Closed", "Resolved", "Completed"]
        
        if status in closed_statuses:
            # Find task with this Jira ticket
            task = graph.get_task_by_jira_ticket(issue_key)
            
            if task:
                # Update task status to complete
                graph.update_task_status(task["id"], "complete")
                print(f"✅ Task '{task['name']}' marked as complete (Jira ticket {issue_key} closed)")
                
                return {
                    "status": "success",
                    "message": f"Task '{task['name']}' updated to complete",
                    "task_id": task["id"],
                    "jira_ticket": issue_key
                }
            else:
                print(f"⚠️ No task found for Jira ticket {issue_key}")
                return {
                    "status": "warning",
                    "message": f"No task found for Jira ticket {issue_key}",
                    "jira_ticket": issue_key
                }
        else:
            print(f"ℹ️ Ticket {issue_key} status changed to {status} (not a closed status)")
            return {
                "status": "info",
                "message": f"Ticket status updated to {status}",
                "jira_ticket": issue_key,
                "status_name": status
            }
        
    except Exception as e:
        print(f"❌ Error processing Jira webhook: {e}")
        raise HTTPException(status_code=500, detail=f"Error processing webhook: {str(e)}")


@router.post("/jira/ticket-created")
async def jira_ticket_created(request: Request):
    """
    Webhook endpoint for Jira ticket creation events.
    Can be used to log or track when tickets are created.
    """
    
    try:
        payload = await request.json()
        
        webhook_event = payload.get("webhookEvent")
        issue = payload.get("issue", {})
        issue_key = issue.get("key")
        summary = issue.get("fields", {}).get("summary", "")
        
        print(f"🎟️ Jira Ticket Created: {issue_key} - {summary}")
        
        return {
            "status": "success",
            "message": "Ticket creation event received",
            "jira_ticket": issue_key
        }
        
    except Exception as e:
        print(f"❌ Error processing ticket creation webhook: {e}")
        raise HTTPException(status_code=500, detail=f"Error processing webhook: {str(e)}")
