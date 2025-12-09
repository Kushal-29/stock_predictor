import numpy as np
import tensorflow as tf
from tensorflow.keras.models import Sequential, load_model, save_model
from tensorflow.keras.layers import LSTM, Dense, Dropout
import os
import pickle
import hashlib
from datetime import datetime, timedelta
from utils.preprocessor import create_sequences
import warnings
warnings.filterwarnings('ignore')

# Model cache directory
MODEL_CACHE_DIR = 'models/saved_models'
os.makedirs(MODEL_CACHE_DIR, exist_ok=True)

def get_model_hash(ticker, days):
    """Generate unique hash for model cache"""
    key = f"{ticker}_{days}_{datetime.now().strftime('%Y-%m')}"  # Cache monthly
    return hashlib.md5(key.encode()).hexdigest()

def create_lightweight_lstm(input_shape):
    """
    Create FAST LSTM model (optimized for speed)
    """
    model = Sequential([
        LSTM(units=50, return_sequences=False, input_shape=input_shape),
        Dropout(0.2),
        Dense(units=25, activation='relu'),
        Dense(units=1)
    ])
    
    optimizer = tf.keras.optimizers.Adam(learning_rate=0.01)
    model.compile(optimizer=optimizer, loss='mean_squared_error', metrics=['mae'])
    
    return model

def load_cached_model(ticker, days):
    """Load cached model if exists"""
    model_hash = get_model_hash(ticker, days)
    model_path = os.path.join(MODEL_CACHE_DIR, f'{model_hash}.h5')
    scaler_path = os.path.join(MODEL_CACHE_DIR, f'{model_hash}_scaler.pkl')
    
    if os.path.exists(model_path) and os.path.exists(scaler_path):
        try:
            model = load_model(model_path)
            with open(scaler_path, 'rb') as f:
                scaler = pickle.load(f)
            print(f"✓ Loaded cached model for {ticker}")
            return model, scaler, True
        except:
            pass
    
    return None, None, False

def save_model_cache(model, scaler, ticker, days):
    """Save model to cache"""
    model_hash = get_model_hash(ticker, days)
    model_path = os.path.join(MODEL_CACHE_DIR, f'{model_hash}.h5')
    scaler_path = os.path.join(MODEL_CACHE_DIR, f'{model_hash}_scaler.pkl')
    
    try:
        model.save(model_path)
        with open(scaler_path, 'wb') as f:
            pickle.dump(scaler, f)
        print(f"✓ Cached model for {ticker}")
    except Exception as e:
        print(f"✗ Failed to cache model: {e}")

def train_and_predict_fast(scaled_data, ticker, days_to_predict=30, look_back=30):
    """
    OPTIMIZED version - 10x faster training
    """
    # Check cache first
    cached_model, cached_scaler, is_cached = load_cached_model(ticker, days_to_predict)
    if is_cached and cached_model is not None:
        # Use cached model for predictions
        X, y = create_sequences(scaled_data, look_back)
        X = X.reshape(X.shape[0], look_back, 1)
        
        # Test predictions
        split_idx = int(0.8 * len(X))
        X_test = X[split_idx:]
        test_predictions = cached_model.predict(X_test, verbose=0, batch_size=32)
        
        # Future predictions
        future_predictions = []
        last_sequence = X[-1].flatten() if len(X) > 0 else X[split_idx:][-1].flatten()
        
        for _ in range(days_to_predict):
            current_input = last_sequence.reshape(1, look_back, 1)
            next_pred = cached_model.predict(current_input, verbose=0, batch_size=32)[0, 0]
            future_predictions.append(next_pred)
            last_sequence = np.append(last_sequence[1:], next_pred)
        
        return np.array(future_predictions), test_predictions.flatten(), cached_model
    
    # No cache found, train new model (FAST)
    X, y = create_sequences(scaled_data, look_back)
    
    # Split data (80% train, 20% test)
    split_idx = int(0.8 * len(X))
    X_train, X_test = X[:split_idx], X[split_idx:]
    y_train, y_test = y[:split_idx], y[split_idx:]
    
    # Reshape for LSTM
    X_train = X_train.reshape(X_train.shape[0], look_back, 1)
    X_test = X_test.reshape(X_test.shape[0], look_back, 1)
    
    # Create FAST model
    model = create_lightweight_lstm((look_back, 1))
    
    # FAST training (only 30 epochs)
    model.fit(
        X_train, y_train,
        epochs=30,  # Reduced from 100
        batch_size=16,  # Smaller batch for speed
        validation_split=0.1,
        verbose=0,
        callbacks=[
            tf.keras.callbacks.EarlyStopping(
                monitor='val_loss', 
                patience=5, 
                restore_best_weights=True
            )
        ]
    )
    
    # Predict on test data
    test_predictions = model.predict(X_test, verbose=0, batch_size=32)
    
    # Predict future days
    future_predictions = []
    last_sequence = X_test[-1].flatten() if len(X_test) > 0 else X_train[-1].flatten()
    
    for _ in range(days_to_predict):
        current_input = last_sequence.reshape(1, look_back, 1)
        next_pred = model.predict(current_input, verbose=0, batch_size=32)[0, 0]
        future_predictions.append(next_pred)
        last_sequence = np.append(last_sequence[1:], next_pred)
    
    return np.array(future_predictions), test_predictions.flatten(), model

# Alias for backward compatibility
train_and_predict = train_and_predict_fast
create_lstm_model = create_lightweight_lstm