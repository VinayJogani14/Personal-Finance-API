"""
Example API Client for Personal Finance API
Demonstrates how to interact with all microservices
"""
import requests
from datetime import date, timedelta
from typing import Optional, Dict, List
import json


class FinanceAPIClient:
    """Client for interacting with Personal Finance API"""
    
    def __init__(self, base_url: str = "http://localhost"):
        self.base_url = base_url
        self.auth_url = f"{base_url}:8001"
        self.transaction_url = f"{base_url}:8002"
        self.budget_url = f"{base_url}:8003"
        self.analytics_url = f"{base_url}:8004"
        self.token: Optional[str] = None
        self.user_info: Optional[Dict] = None
    
    def _headers(self) -> Dict[str, str]:
        """Get headers with authentication"""
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers
    
    # Authentication Methods
    def register(self, username: str, email: str, password: str) -> Dict:
        """Register a new user"""
        response = requests.post(
            f"{self.auth_url}/api/auth/register",
            json={
                "username": username,
                "email": email,
                "password": password
            }
        )
        response.raise_for_status()
        return response.json()
    
    def login(self, username: str, password: str) -> Dict:
        """Login and get access token"""
        response = requests.post(
            f"{self.auth_url}/api/auth/login",
            json={
                "username": username,
                "password": password
            }
        )
        response.raise_for_status()
        data = response.json()
        self.token = data["access_token"]
        self.user_info = data["user"]
        return data
    
    def get_current_user(self) -> Dict:
        """Get current user information"""
        response = requests.get(
            f"{self.auth_url}/api/auth/me",
            headers=self._headers()
        )
        response.raise_for_status()
        return response.json()
    
    # Transaction Methods
    def create_transaction(
        self,
        transaction_type: str,
        amount: float,
        category: str,
        description: Optional[str] = None,
        transaction_date: Optional[date] = None
    ) -> Dict:
        """Create a new transaction"""
        if transaction_date is None:
            transaction_date = date.today()
        
        response = requests.post(
            f"{self.transaction_url}/api/transactions",
            headers=self._headers(),
            json={
                "type": transaction_type,
                "amount": amount,
                "category": category,
                "description": description,
                "date": transaction_date.isoformat()
            }
        )
        response.raise_for_status()
        return response.json()
    
    def get_transactions(
        self,
        skip: int = 0,
        limit: int = 100,
        transaction_type: Optional[str] = None,
        category: Optional[str] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> List[Dict]:
        """Get transactions with filters"""
        params = {"skip": skip, "limit": limit}
        if transaction_type:
            params["transaction_type"] = transaction_type
        if category:
            params["category"] = category
        if start_date:
            params["start_date"] = start_date.isoformat()
        if end_date:
            params["end_date"] = end_date.isoformat()
        
        response = requests.get(
            f"{self.transaction_url}/api/transactions",
            headers=self._headers(),
            params=params
        )
        response.raise_for_status()
        return response.json()
    
    def get_transaction(self, transaction_id: int) -> Dict:
        """Get a specific transaction"""
        response = requests.get(
            f"{self.transaction_url}/api/transactions/{transaction_id}",
            headers=self._headers()
        )
        response.raise_for_status()
        return response.json()
    
    def update_transaction(self, transaction_id: int, **updates) -> Dict:
        """Update a transaction"""
        response = requests.put(
            f"{self.transaction_url}/api/transactions/{transaction_id}",
            headers=self._headers(),
            json=updates
        )
        response.raise_for_status()
        return response.json()
    
    def delete_transaction(self, transaction_id: int) -> None:
        """Delete a transaction"""
        response = requests.delete(
            f"{self.transaction_url}/api/transactions/{transaction_id}",
            headers=self._headers()
        )
        response.raise_for_status()
    
    def get_transaction_summary(
        self,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> Dict:
        """Get transaction summary"""
        params = {}
        if start_date:
            params["start_date"] = start_date.isoformat()
        if end_date:
            params["end_date"] = end_date.isoformat()
        
        response = requests.get(
            f"{self.transaction_url}/api/transactions/summary/all",
            headers=self._headers(),
            params=params
        )
        response.raise_for_status()
        return response.json()
    
    # Budget Methods
    def create_budget(
        self,
        category: str,
        amount: float,
        period: str,
        start_date: date,
        end_date: date,
        alert_threshold: float = 80.0
    ) -> Dict:
        """Create a new budget"""
        response = requests.post(
            f"{self.budget_url}/api/budgets",
            headers=self._headers(),
            json={
                "category": category,
                "amount": amount,
                "period": period,
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
                "alert_threshold": alert_threshold
            }
        )
        response.raise_for_status()
        return response.json()
    
    def get_budgets(self) -> List[Dict]:
        """Get all budgets"""
        response = requests.get(
            f"{self.budget_url}/api/budgets",
            headers=self._headers()
        )
        response.raise_for_status()
        return response.json()
    
    def get_budget(self, budget_id: int) -> Dict:
        """Get a specific budget"""
        response = requests.get(
            f"{self.budget_url}/api/budgets/{budget_id}",
            headers=self._headers()
        )
        response.raise_for_status()
        return response.json()
    
    def get_budget_status(self, budget_id: int) -> Dict:
        """Get budget status with spending information"""
        response = requests.get(
            f"{self.budget_url}/api/budgets/{budget_id}/status",
            headers=self._headers()
        )
        response.raise_for_status()
        return response.json()
    
    def update_budget(self, budget_id: int, **updates) -> Dict:
        """Update a budget"""
        response = requests.put(
            f"{self.budget_url}/api/budgets/{budget_id}",
            headers=self._headers(),
            json=updates
        )
        response.raise_for_status()
        return response.json()
    
    def delete_budget(self, budget_id: int) -> None:
        """Delete a budget"""
        response = requests.delete(
            f"{self.budget_url}/api/budgets/{budget_id}",
            headers=self._headers()
        )
        response.raise_for_status()
    
    # Analytics Methods
    def get_spending_by_category(
        self,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> Dict:
        """Get spending breakdown by category"""
        params = {}
        if start_date:
            params["start_date"] = start_date.isoformat()
        if end_date:
            params["end_date"] = end_date.isoformat()
        
        response = requests.get(
            f"{self.analytics_url}/api/analytics/spending-by-category",
            headers=self._headers(),
            params=params
        )
        response.raise_for_status()
        return response.json()
    
    def get_spending_trends(self, period: str = "monthly", months: int = 6) -> Dict:
        """Get spending trends over time"""
        response = requests.get(
            f"{self.analytics_url}/api/analytics/trends",
            headers=self._headers(),
            params={"period": period, "months": months}
        )
        response.raise_for_status()
        return response.json()
    
    def get_analytics_summary(
        self,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> Dict:
        """Get comprehensive analytics summary"""
        params = {}
        if start_date:
            params["start_date"] = start_date.isoformat()
        if end_date:
            params["end_date"] = end_date.isoformat()
        
        response = requests.get(
            f"{self.analytics_url}/api/analytics/summary",
            headers=self._headers(),
            params=params
        )
        response.raise_for_status()
        return response.json()


# Example Usage
def main():
    """Example usage of the Finance API Client"""
    client = FinanceAPIClient()
    
    # 1. Register and Login
    print("=== Authentication ===")
    try:
        user = client.register(
            username="demo_user",
            email="demo@example.com",
            password="demo123456"
        )
        print(f"✓ User registered: {user['username']}")
    except requests.HTTPError as e:
        if "already registered" in str(e.response.text):
            print("✓ User already exists")
        else:
            raise
    
    # Login
    login_data = client.login("demo_user", "demo123456")
    print(f"✓ Logged in as: {login_data['user']['username']}")
    
    # 2. Create Transactions
    print("\n=== Transactions ===")
    
    # Income
    income = client.create_transaction(
        transaction_type="income",
        amount=3000.00,
        category="salary",
        description="Monthly salary"
    )
    print(f"✓ Income created: ${income['amount']}")
    
    # Expenses
    expenses = [
        ("expense", 50.00, "food", "Groceries"),
        ("expense", 30.00, "transport", "Gas"),
        ("expense", 100.00, "utilities", "Electric bill"),
    ]
    
    for trans_type, amount, category, desc in expenses:
        trans = client.create_transaction(trans_type, amount, category, desc)
        print(f"✓ Expense created: ${trans['amount']} - {trans['category']}")
    
    # Get summary
    summary = client.get_transaction_summary()
    print(f"\n💰 Summary:")
    print(f"  Income: ${summary['total_income']}")
    print(f"  Expenses: ${summary['total_expense']}")
    print(f"  Balance: ${summary['balance']}")
    
    # 3. Create Budget
    print("\n=== Budgets ===")
    
    today = date.today()
    month_end = date(today.year, today.month + 1, 1) - timedelta(days=1)
    
    budget = client.create_budget(
        category="food",
        amount=500.00,
        period="monthly",
        start_date=today,
        end_date=month_end,
        alert_threshold=80.0
    )
    print(f"✓ Budget created for {budget['category']}: ${budget['amount']}")
    
    # Check budget status
    status = client.get_budget_status(budget['id'])
    print(f"  Spent: ${status['spent']}")
    print(f"  Remaining: ${status['remaining']}")
    print(f"  Usage: {status['percentage_used']}%")
    if status['alert_triggered']:
        print("  ⚠️ Alert: Budget threshold exceeded!")
    
    # 4. Get Analytics
    print("\n=== Analytics ===")
    
    # Category breakdown
    category_analytics = client.get_spending_by_category()
    print("Spending by Category:")
    for cat in category_analytics['categories']:
        print(f"  {cat['category']}: ${cat['total']} ({cat['percentage']}%)")
    
    # Trends
    trends = client.get_spending_trends(period="monthly", months=3)
    print(f"\nAverage Monthly Income: ${trends['average_income']}")
    print(f"Average Monthly Expenses: ${trends['average_expense']}")
    
    # Overall summary
    analytics_summary = client.get_analytics_summary()
    print(f"\nTop Spending Category: {analytics_summary['top_category']} (${analytics_summary['top_category_amount']})")
    print(f"Total Transactions: {analytics_summary['transaction_count']}")
    
    print("\n✓ All operations completed successfully!")


if __name__ == "__main__":
    main()