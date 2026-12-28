
import requests


class APIClient:
    def __init__(self, base_url="http://127.0.0.1:8000/api/v1"):
        self.base_url = base_url.rstrip("/")
        self.token = None

    def set_token(self, token):
        self.token = token

    def clear_token(self):
        self.token = None

    def _request(self, method, endpoint, **kwargs):
        headers = kwargs.pop("headers", {})

        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"

        try:
            response = requests.request(
                method,
                f"{self.base_url}{endpoint}",
                headers=headers,
                timeout=30,
                **kwargs,
            )
            response.raise_for_status()

            if response.status_code == 204:
                return None

            return response.json()

        except requests.HTTPError as exc:
            try:
                detail = exc.response.json().get("detail", str(exc))
            except (ValueError, AttributeError):
                detail = str(exc)
            raise RuntimeError(str(detail)) from exc

        except requests.RequestException as exc:
            raise RuntimeError(
                f"Backend connection failed: {exc}"
            ) from exc

    def register(self, full_name, email, password):
        return self._request(
            "POST",
            "/auth/register",
            json={
                "full_name": full_name,
                "email": email,
                "password": password,
            },
        )

    def login(self, email, password):
        return self._request(
            "POST",
            "/auth/login",
            json={
                "email": email,
                "password": password,
            },
        )

    def create_ticket(
        self,
        customer_id,
        subject,
        description,
        category=None,
        priority="medium",
    ):
        return self._request(
            "POST",
            "/tickets/",
            json={
                "customer_id": customer_id,
                "subject": subject,
                "description": description,
                "category": category or None,
                "priority": priority,
            },
        )

    def get_tickets(self):
        return self._request("GET", "/tickets/")
    def update_ticket(self, ticket_id, updates):
        return self._request(
            "PATCH",
            f"/tickets/{ticket_id}",
            json=updates,
        )

    def create_conversation(self, ticket_id, channel="web"):
        return self._request(
            "POST",
            "/conversations/",
            json={
                "ticket_id": ticket_id,
                "channel": channel,
            },
        )

    def get_conversations(self, ticket_id):
        return self._request(
            "GET",
            f"/conversations/ticket/{ticket_id}",
        )

    def get_messages(self, conversation_id):
        return self._request(
            "GET",
            f"/messages/conversation/{conversation_id}",
        )

    def send_agent_message(self, conversation_id, content):
        return self._request(
            "POST",
            "/agent/messages",
            json={
                "conversation_id": conversation_id,
                "content": content,
            },
        )

    def get_approvals(self):
        return self._request("GET", "/approvals/")

    def get_resolution_actions(self):
        return self._request(
            "GET",
            "/resolutions/",
            params={"skip": 0, "limit": 100},
        )

    def approve(self, approval_id, comment=""):
        return self._request(
            "POST",
            f"/approvals/{approval_id}/approve",
            json={"review_comment": comment},
        )

    def reject(self, approval_id, comment=""):
        return self._request(
            "POST",
            f"/approvals/{approval_id}/reject",
            json={"review_comment": comment},
        )
