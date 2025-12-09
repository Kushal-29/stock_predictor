import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler

def preprocess_data(df, look_back=30):
    """
    FAST preprocessing with smaller lookback
    Handles dates properly
    """
    if len(df) < look_back * 2:
        look_back = max(10, len(df) // 2)  # Minimum 10 days
    
    # Extract closing prices
    closing_prices = df['Close'].values.reshape(-1, 1)
    
    # Extract dates - ensure they're proper datetime
    dates = df['Date'].values
    if len(dates) > 0 and not isinstance(dates[0], (pd.Timestamp, datetime)):
        dates = pd.to_datetime(dates)
    
    # Scale the data
    scaler = MinMaxScaler(feature_range=(0, 1))
    scaled_data = scaler.fit_transform(closing_prices)
    
    return scaled_data, scaler, dates

def create_sequences(data, look_back=30):
    """
    Create sequences for LSTM input (optimized)
    """
    X, y = [], []
    
    # Use numpy for speed
    data_flat = data.flatten()
    
    for i in range(look_back, len(data_flat)):
        X.append(data_flat[i-look_back:i])
        y.append(data_flat[i])
    
    return np.array(X, dtype=np.float32), np.array(y, dtype=np.float32)