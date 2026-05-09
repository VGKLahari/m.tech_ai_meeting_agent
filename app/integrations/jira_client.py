import requests
from typing import Optional, Dict


class JiraClient:
    """
    Jira integration client for creating and managing tickets
    """

    def __init__(
        self,
        jira_url: str = "https://your-jira-instance.atlassian.net",
        email: str = "your-email@example.com",
        api_token: str = "your-api-token"
    ):
        self.jira_url = jira_url.rstrip("/")
        self.email = email
        self.api_token = api_token
        self.base_url = f"{self.jira_url}/rest/api/3"
        self.headers = {
            "Accept": "application/json",
            "Content-Type": "application/json"
        }
        self.auth = (email, api_token)

    def get_user_by_email(self, email: str) -> Optional[Dict]:
        """
        Find a Jira user by email address
        
        Args:
            email: Email address to search for
            
        Returns:
            Dict with user info or None if not found
        """
        try:
            url = f"{self.base_url}/user/search"
            params = {"query": email}
            response = requests.get(
                url,
                params=params,
                headers=self.headers,
                auth=self.auth,
                timeout=10
            )
            
            if response.status_code == 200:
                users = response.json()
                if users:
                    return users[0]  # Return first match
            return None
        except Exception as e:
            print(f"❌ Error finding user by email: {e}")
            return None

    def create_ticket(
        self,
        project_key: str,
        issue_type: str = "Task",
        summary: str = "",
        description: str = "",
        assignee: Optional[str] = None,
        deadline: Optional[str] = None
    ) -> Optional[Dict]:
        """
        Create a Jira ticket
        
        Args:
            project_key: Jira project key (e.g., 'PROJ')
            issue_type: Type of issue (Task, Bug, Story, etc.)
            summary: Issue title
            description: Issue description
            assignee: Email or username of assignee
            deadline: Deadline in YYYY-MM-DD format
            
        Returns:
            Dict with ticket info (key, id, url) or None if failed
        """
        
        url = f"{self.base_url}/issue"
        
        # Build request payload
        payload = {
            "fields": {
                "project": {"key": project_key},
                "issuetype": {"name": issue_type},
                "summary": summary,
                "description": {
                    "version": 1,
                    "type": "doc",
                    "content": [
                        {
                            "type": "paragraph",
                            "content": [
                                {
                                    "type": "text",
                                    "text": description
                                }
                            ]
                        }
                    ]
                }
            }
        }
        
        # Add assignee if provided
        if assignee:
            # For Jira Cloud, use accountId instead of emailAddress
            # Hardcoded accountId for lahari.vundavalli@gmail.com
            if assignee == "lahari.vundavalli@gmail.com":
                payload["fields"]["assignee"] = {"accountId": "60cd6a53b215610069d1017d"}
            else:
                # For other emails, try to find the accountId
                user_info = self.get_user_by_email(assignee)
                if user_info and user_info.get("accountId"):
                    payload["fields"]["assignee"] = {"accountId": user_info["accountId"]}
                else:
                    print(f"⚠️  Could not find Jira user for email: {assignee}")

        
        # Add due date if provided
        if deadline:
            payload["fields"]["duedate"] = deadline
        
        try:
            print(f"📤 Creating Jira ticket with payload: {payload}")
            response = requests.post(
                url,
                json=payload,
                headers=self.headers,
                auth=self.auth,
                timeout=10
            )
            
            if response.status_code in [200, 201]:
                data = response.json()
                ticket_key = data.get("key")
                ticket_id = data.get("id")
                ticket_url = f"{self.jira_url}/browse/{ticket_key}"
                
                print(f"✅ Created Jira ticket: {ticket_key}")
                
                return {
                    "key": ticket_key,
                    "id": ticket_id,
                    "url": ticket_url
                }
            else:
                print(f"❌ Jira Error {response.status_code}: {response.text}")
                return None
                
        except Exception as e:
            print(f"❌ Error creating Jira ticket: {e}")
            return None

    def get_ticket(self, ticket_key: str) -> Optional[Dict]:
        """
        Get ticket details by key
        
        Args:
            ticket_key: Jira ticket key (e.g., 'PROJ-123')
            
        Returns:
            Dict with ticket info or None if failed
        """
        
        url = f"{self.base_url}/issue/{ticket_key}"
        
        try:
            response = requests.get(
                url,
                headers=self.headers,
                auth=self.auth,
                timeout=10
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                print(f"❌ Error fetching ticket {ticket_key}: {response.status_code}")
                return None
                
        except Exception as e:
            print(f"❌ Error fetching Jira ticket: {e}")
            return None

    def get_ticket_status(self, ticket_key: str) -> Optional[str]:
        """
        Get current status of a ticket
        
        Args:
            ticket_key: Jira ticket key (e.g., 'PROJ-123')
            
        Returns:
            Status name (e.g., 'To Do', 'In Progress', 'Done') or None
        """
        
        ticket = self.get_ticket(ticket_key)
        
        if ticket:
            return ticket.get("fields", {}).get("status", {}).get("name")
        
        return None

    def is_ticket_closed(self, ticket_key: str) -> bool:
        """
        Check if a ticket is closed/done
        
        Args:
            ticket_key: Jira ticket key (e.g., 'PROJ-123')
            
        Returns:
            True if ticket is closed, False otherwise
        """
        
        status = self.get_ticket_status(ticket_key)
        
        if status:
            closed_statuses = ["Done", "Closed", "Resolved", "Completed"]
            return status in closed_statuses
        
        return False

    def transition_ticket(
        self,
        ticket_key: str,
        transition_name: str
    ) -> bool:
        """
        Transition a ticket to a different status
        
        Args:
            ticket_key: Jira ticket key (e.g., 'PROJ-123')
            transition_name: Name of transition (e.g., 'Done')
            
        Returns:
            True if successful, False otherwise
        """
        
        url = f"{self.base_url}/issue/{ticket_key}/transitions"
        
        try:
            # First, get available transitions
            response = requests.get(
                url,
                headers=self.headers,
                auth=self.auth,
                timeout=10
            )
            
            if response.status_code == 200:
                transitions = response.json().get("transitions", [])
                
                # Find transition ID
                transition_id = None
                for t in transitions:
                    if t.get("name").lower() == transition_name.lower():
                        transition_id = t.get("id")
                        break
                
                if not transition_id:
                    print(f"❌ Transition '{transition_name}' not found")
                    return False
                
                # Perform transition
                payload = {"transition": {"id": transition_id}}
                
                transition_response = requests.post(
                    url,
                    json=payload,
                    headers=self.headers,
                    auth=self.auth,
                    timeout=10
                )
                
                if transition_response.status_code in [200, 204]:
                    print(f"✅ Transitioned {ticket_key} to {transition_name}")
                    return True
                else:
                    print(f"❌ Error transitioning ticket: {transition_response.text}")
                    return False
            else:
                print(f"❌ Error fetching transitions: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Error transitioning Jira ticket: {e}")
            return False
