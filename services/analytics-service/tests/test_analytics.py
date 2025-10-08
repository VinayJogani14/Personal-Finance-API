"""
Tests for Analytics Service
Tests spending analysis, trends, and insights
"""
import pytest
from unittest.mock import AsyncMock, patch
from datetime import date, timedelta
from app import analytics


@pytest.mark.asyncio
async def test_get_spending_by_category_empty():
    """Test spending by category with no transactions"""
    with patch('app.analytics.get_transactions') as mock_get:
        mock_get.return_value = []
        
        result = await analytics.get_spending_by_category(1, None, None)
        
        assert result.total_spending == 0.0
        assert len(result.categories) == 0


@pytest.mark.asyncio
async def test_get_spending_by_category_single_category():
    """Test spending analysis with single category"""
    with patch('app.analytics.get_transactions') as mock_get:
        mock_get.return_value = [
            {"type": "expense", "amount": 100.0, "category": "food"},
            {"type": "expense", "amount": 50.0, "category": "food"},
        ]
        
        result = await analytics.get_spending_by_category(1, None, None)
        
        assert result.total_spending == 150.0
        assert len(result.categories) == 1
        assert result.categories[0].category == "food"
        assert result.categories[0].total == 150.0
        assert result.categories[0].percentage == 100.0
        assert result.categories[0].transaction_count == 2


@pytest.mark.asyncio
async def test_get_spending_by_category_multiple_categories():
    """Test spending analysis with multiple categories"""
    with patch('app.analytics.get_transactions') as mock_get:
        mock_get.return_value = [
            {"type": "expense", "amount": 200.0, "category": "food"},
            {"type": "expense", "amount": 100.0, "category": "transport"},
            {"type": "expense", "amount": 50.0, "category": "entertainment"},
            {"type": "income", "amount": 1000.0, "category": "salary"},  # Should be ignored
        ]
        
        result = await analytics.get_spending_by_category(1, None, None)
        
        assert result.total_spending == 350.0
        assert len(result.categories) == 3
        
        # Categories should be sorted by amount (highest first)
        assert result.categories[0].category == "food"
        assert result.categories[0].total == 200.0
        assert result.categories[0].percentage == pytest.approx(57.14, rel=0.1)
        
        assert result.categories[1].category == "transport"
        assert result.categories[1].percentage == pytest.approx(28.57, rel=0.1)
        
        assert result.categories[2].category == "entertainment"
        assert result.categories[2].percentage == pytest.approx(14.29, rel=0.1)


@pytest.mark.asyncio
async def test_get_spending_trends_empty():
    """Test trends with no transactions"""
    with patch('app.analytics.get_transactions') as mock_get:
        mock_get.return_value = []
        
        result = await analytics.get_spending_trends(1, "monthly", 6)
        
        assert len(result.trends) == 0
        assert result.average_income == 0.0
        assert result.average_expense == 0.0


@pytest.mark.asyncio
async def test_get_spending_trends_monthly():
    """Test monthly spending trends"""
    with patch('app.analytics.get_transactions') as mock_get:
        today = date.today()
        last_month = today.replace(day=1) - timedelta(days=1)
        
        mock_get.return_value = [
            {"type": "income", "amount": 3000.0, "date": str(today), "category": "salary"},
            {"type": "expense", "amount": 500.0, "date": str(today), "category": "food"},
            {"type": "income", "amount": 3000.0, "date": str(last_month), "category": "salary"},
            {"type": "expense", "amount": 600.0, "date": str(last_month), "category": "food"},
        ]
        
        result = await analytics.get_spending_trends(1, "monthly", 2)
        
        assert len(result.trends) == 2
        assert result.average_income > 0
        assert result.average_expense > 0


@pytest.mark.asyncio
async def test_get_analytics_summary_comprehensive():
    """Test comprehensive analytics summary"""
    with patch('app.analytics.get_transactions') as mock_get:
        mock_get.return_value = [
            {"type": "income", "amount": 5000.0, "category": "salary"},
            {"type": "expense", "amount": 1000.0, "category": "rent"},
            {"type": "expense", "amount": 500.0, "category": "food"},
            {"type": "expense", "amount": 300.0, "category": "transport"},
            {"type": "expense", "amount": 200.0, "category": "entertainment"},
        ]
        
        result = await analytics.get_analytics_summary(1, None, None)
        
        assert result.total_income == 5000.0
        assert result.total_expense == 2000.0
        assert result.balance == 3000.0
        assert result.top_category == "rent"
        assert result.top_category_amount == 1000.0
        assert result.transaction_count == 5
        assert result.average_transaction == 1400.0


@pytest.mark.asyncio
async def test_get_analytics_summary_no_expenses():
    """Test summary with only income"""
    with patch('app.analytics.get_transactions') as mock_get:
        mock_get.return_value = [
            {"type": "income", "amount": 5000.0, "category": "salary"},
            {"type": "income", "amount": 1000.0, "category": "bonus"},
        ]
        
        result = await analytics.get_analytics_summary(1, None, None)
        
        assert result.total_income == 6000.0
        assert result.total_expense == 0.0
        assert result.balance == 6000.0
        assert result.top_category == "N/A"


@pytest.mark.asyncio
async def test_transaction_service_error_handling():
    """Test handling of transaction service errors"""
    with patch('app.analytics.get_transactions') as mock_get:
        mock_get.side_effect = Exception("Service unavailable")
        
        result = await analytics.get_spending_by_category(1, None, None)
        
        # Should return empty result instead of crashing
        assert result.total_spending == 0.0
        assert len(result.categories) == 0


@pytest.mark.asyncio
async def test_category_spending_with_uncategorized():
    """Test handling of uncategorized transactions"""
    with patch('app.analytics.get_transactions') as mock_get:
        mock_get.return_value = [
            {"type": "expense", "amount": 100.0, "category": "food"},
            {"type": "expense", "amount": 50.0, "category": ""},
            {"type": "expense", "amount": 25.0},  # Missing category
        ]
        
        result = await analytics.get_spending_by_category(1, None, None)
        
        # Should handle missing/empty categories
        assert result.total_spending == 175.0


@pytest.mark.asyncio
async def test_trends_date_grouping():
    """Test that trends correctly group by period"""
    with patch('app.analytics.get_transactions') as mock_get:
        # Create transactions spanning multiple months
        transactions = []
        for month in range(1, 4):
            for day in [5, 15, 25]:
                transactions.append({
                    "type": "expense",
                    "amount": 100.0,
                    "date": f"2025-{month:02d}-{day:02d}",
                    "category": "test"
                })
        
        mock_get.return_value = transactions
        
        result = await analytics.get_spending_trends(1, "monthly", 3)
        
        # Should have 3 monthly periods
        assert len(result.trends) == 3


@pytest.mark.asyncio
async def test_percentage_calculation_precision():
    """Test that percentage calculations are precise"""
    with patch('app.analytics.get_transactions') as mock_get:
        mock_get.return_value = [
            {"type": "expense", "amount": 33.33, "category": "a"},
            {"type": "expense", "amount": 33.33, "category": "b"},
            {"type": "expense", "amount": 33.34, "category": "c"},
        ]
        
        result = await analytics.get_spending_by_category(1, None, None)
        
        # Percentages should add up to 100 (or very close)
        total_percentage = sum(cat.percentage for cat in result.categories)
        assert 99.9 <= total_percentage <= 100.1


@pytest.mark.asyncio
async def test_zero_amount_transactions():
    """Test handling of zero-amount transactions"""
    with patch('app.analytics.get_transactions') as mock_get:
        mock_get.return_value = [
            {"type": "expense", "amount": 0.0, "category": "test"},
            {"type": "expense", "amount": 100.0, "category": "food"},
        ]
        
        result = await analytics.get_spending_by_category(1, None, None)
        
        assert result.total_spending == 100.0
        # Zero amounts should still be counted in transaction count
        food_cat = next(c for c in result.categories if c.category == "food")
        assert food_cat.transaction_count == 1


@pytest.mark.asyncio
async def test_large_number_of_categories():
    """Test analytics with many categories"""
    with patch('app.analytics.get_transactions') as mock_get:
        # Create 50 different categories
        transactions = []
        for i in range(50):
            transactions.append({
                "type": "expense",
                "amount": 10.0 * (i + 1),
                "category": f"category_{i}"
            })
        
        mock_get.return_value = transactions
        
        result = await analytics.get_spending_by_category(1, None, None)
        
        assert len(result.categories) == 50
        # Should be sorted by amount descending
        assert result.categories[0].total > result.categories[-1].total


@pytest.mark.asyncio
async def test_date_range_filtering():
    """Test that date range parameters are passed correctly"""
    start_date = date(2025, 1, 1)
    end_date = date(2025, 1, 31)
    
    with patch('app.analytics.get_transactions') as mock_get:
        mock_get.return_value = []
        
        await analytics.get_spending_by_category(1, start_date, end_date)
        
        # Verify function was called with correct parameters
        mock_get.assert_called_once_with(1, start_date, end_date)


@pytest.mark.asyncio
async def test_trends_calculation_with_mixed_periods():
    """Test trends with income and expenses in same period"""
    with patch('app.analytics.get_transactions') as mock_get:
        mock_get.return_value = [
            {"type": "income", "amount": 3000.0, "date": "2025-01-15", "category": "salary"},
            {"type": "expense", "amount": 500.0, "date": "2025-01-20", "category": "food"},
            {"type": "expense", "amount": 300.0, "date": "2025-01-25", "category": "transport"},
        ]
        
        result = await analytics.get_spending_trends(1, "monthly", 1)
        
        assert len(result.trends) >= 1
        trend = result.trends[0]
        assert trend.income == 3000.0
        assert trend.expense == 800.0
        assert trend.balance == 2200.0