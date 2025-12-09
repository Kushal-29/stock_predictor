import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

# Cache for stock data
_data_cache = {}
_CACHE_DURATION = 3600  # 1 hour cache

def fetch_stock_data_fast(ticker, period='1y'):
    """
    FAST data fetching with caching
    Returns DataFrame with proper datetime objects
    """
    cache_key = f"{ticker}_{period}"
    current_time = datetime.now()
    
    # Check cache
    if cache_key in _data_cache:
        cached_time, df = _data_cache[cache_key]
        if (current_time - cached_time).total_seconds() < _CACHE_DURATION:
            print(f"✓ Using cached data for {ticker}")
            return df.copy()
    
    try:
        print(f"📥 Fetching data for {ticker}...")
        
        # Use yfinance with proper parameters
        stock = yf.Ticker(ticker)
        
        # Get data - ensure proper datetime format
        df = stock.history(period=period, auto_adjust=True)
        
        if df.empty:
            # Try with different period
            df = stock.history(period="6mo", auto_adjust=True)
        
        if df.empty:
            return pd.DataFrame()
        
        # Reset index to get Date as column
        df = df.reset_index()
        
        # Ensure Date column is proper datetime
        if 'Date' in df.columns:
            df['Date'] = pd.to_datetime(df['Date'])
        
        # Keep only necessary columns
        if 'Date' in df.columns and 'Close' in df.columns:
            result = df[['Date', 'Close']].copy()
            
            # Cache the result
            _data_cache[cache_key] = (current_time, result.copy())
            
            print(f"✓ Fetched {len(result)} days of data for {ticker}")
            return result
        else:
            return pd.DataFrame()
    
    except Exception as e:
        print(f"✗ Error fetching {ticker}: {str(e)[:100]}...")
        return pd.DataFrame()

# Alias for backward compatibility
fetch_stock_data = fetch_stock_data_fast