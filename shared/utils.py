"""
Shared utility functions across all services
"""
import logging
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
import json


def setup_logging(service_name: str, level: str = "INFO") -> logging.Logger:
    """
    Configure logging for a service
    
    Args:
        service_name: Name of the service
        level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        
    Returns:
        Configured logger
    """
    logging.basicConfig(
        level=getattr(logging, level),
        format=f'%(asctime)s - {service_name} - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    logger = logging.getLogger(service_name)
    return logger


def validate_date_range(start_date: Optional[datetime], end_date: Optional[datetime]) -> bool:
    """
    Validate that date range is logical
    
    Args:
        start_date: Start date
        end_date: End date
        
    Returns:
        True if valid, False otherwise
    """
    if start_date and end_date:
        return start_date <= end_date
    return True


def calculate_percentage(part: float, total: float, precision: int = 2) -> float:
    """
    Calculate percentage with error handling
    
    Args:
        part: Part value
        total: Total value
        precision: Decimal places for rounding
        
    Returns:
        Percentage value
    """
    if total == 0:
        return 0.0
    return round((part / total) * 100, precision)


def sanitize_category(category: str) -> str:
    """
    Sanitize and normalize category name
    
    Args:
        category: Raw category string
        
    Returns:
        Normalized category string
    """
    if not category:
        return "uncategorized"
    return category.lower().strip()


def format_currency(amount: float, currency: str = "USD") -> str:
    """
    Format amount as currency
    
    Args:
        amount: Amount to format
        currency: Currency code
        
    Returns:
        Formatted currency string
    """
    if currency == "USD":
        return f"${amount:,.2f}"
    return f"{amount:,.2f} {currency}"


def parse_period(period_str: str) -> Optional[timedelta]:
    """
    Parse period string to timedelta
    
    Args:
        period_str: Period string (e.g., "weekly", "monthly", "yearly")
        
    Returns:
        timedelta object or None
    """
    periods = {
        "daily": timedelta(days=1),
        "weekly": timedelta(weeks=1),
        "monthly": timedelta(days=30),
        "yearly": timedelta(days=365)
    }
    return periods.get(period_str.lower())


def calculate_date_range_for_period(period: str, months: int = 1) -> tuple:
    """
    Calculate start and end dates for a given period
    
    Args:
        period: Period type (monthly, weekly, etc.)
        months: Number of months to go back
        
    Returns:
        Tuple of (start_date, end_date)
    """
    end_date = datetime.now().date()
    
    if period == "monthly":
        start_date = end_date - timedelta(days=months * 30)
    elif period == "weekly":
        start_date = end_date - timedelta(weeks=months * 4)
    elif period == "yearly":
        start_date = end_date - timedelta(days=months * 365)
    else:
        start_date = end_date - timedelta(days=30)
    
    return start_date, end_date


def truncate_string(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """
    Truncate string to maximum length
    
    Args:
        text: Text to truncate
        max_length: Maximum length
        suffix: Suffix to add when truncated
        
    Returns:
        Truncated string
    """
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix


def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """
    Safely divide two numbers, handling division by zero
    
    Args:
        numerator: Numerator
        denominator: Denominator
        default: Default value if division fails
        
    Returns:
        Result of division or default
    """
    try:
        if denominator == 0:
            return default
        return numerator / denominator
    except (TypeError, ZeroDivisionError):
        return default


def chunk_list(lst: list, chunk_size: int) -> list:
    """
    Split list into chunks
    
    Args:
        lst: List to chunk
        chunk_size: Size of each chunk
        
    Returns:
        List of chunks
    """
    return [lst[i:i + chunk_size] for i in range(0, len(lst), chunk_size)]


def deep_merge_dicts(dict1: Dict[str, Any], dict2: Dict[str, Any]) -> Dict[str, Any]:
    """
    Deep merge two dictionaries
    
    Args:
        dict1: First dictionary
        dict2: Second dictionary (takes precedence)
        
    Returns:
        Merged dictionary
    """
    result = dict1.copy()
    
    for key, value in dict2.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = deep_merge_dicts(result[key], value)
        else:
            result[key] = value
    
    return result


def is_valid_email(email: str) -> bool:
    """
    Basic email validation
    
    Args:
        email: Email address to validate
        
    Returns:
        True if valid format
    """
    import re
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))


def generate_cache_key(*args, **kwargs) -> str:
    """
    Generate cache key from arguments
    
    Args:
        *args: Positional arguments
        **kwargs: Keyword arguments
        
    Returns:
        Cache key string
    """
    parts = [str(arg) for arg in args]
    parts.extend(f"{k}:{v}" for k, v in sorted(kwargs.items()))
    return ":".join(parts)


def retry_with_backoff(func, max_retries: int = 3, initial_delay: float = 1.0):
    """
    Retry function with exponential backoff
    
    Args:
        func: Function to retry
        max_retries: Maximum number of retries
        initial_delay: Initial delay in seconds
        
    Returns:
        Function result or raises last exception
    """
    import time
    
    delay = initial_delay
    last_exception = None
    
    for attempt in range(max_retries):
        try:
            return func()
        except Exception as e:
            last_exception = e
            if attempt < max_retries - 1:
                time.sleep(delay)
                delay *= 2
    
    raise last_exception


def get_fiscal_quarter(date_obj: datetime) -> int:
    """
    Get fiscal quarter for a date
    
    Args:
        date_obj: Date to check
        
    Returns:
        Quarter number (1-4)
    """
    month = date_obj.month
    return (month - 1) // 3 + 1


def format_large_number(num: float, precision: int = 1) -> str:
    """
    Format large numbers with K, M, B suffixes
    
    Args:
        num: Number to format
        precision: Decimal precision
        
    Returns:
        Formatted string
    """
    if abs(num) >= 1_000_000_000:
        return f"{num / 1_000_000_000:.{precision}f}B"
    elif abs(num) >= 1_000_000:
        return f"{num / 1_000_000:.{precision}f}M"
    elif abs(num) >= 1_000:
        return f"{num / 1_000:.{precision}f}K"
    else:
        return f"{num:.{precision}f}"


class DateTimeEncoder(json.JSONEncoder):
    """JSON encoder that handles datetime objects"""
    
    def default(self, obj):
        if isinstance(obj, (datetime, )):
            return obj.isoformat()
        return super().default(obj)