"""
SIMPLE DEBUG VERSION - No date errors
"""
from flask import Flask, render_template, request, jsonify
import yfinance as yf
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from sklearn.preprocessing import MinMaxScaler
from sklearn.neural_network import MLPRegressor
import warnings
warnings.filterwarnings('ignore')

app = Flask(__name__)

class FastPredictor:
    def __init__(self):
        self.scaler = MinMaxScaler()
    
    def predict(self, ticker, days=30):
        try:
            # Get data
            stock = yf.Ticker(ticker)
            df = stock.history(period="1y")
            
            if df.empty:
                return None
            
            prices = df['Close'].values
            
            # Scale
            scaled = self.scaler.fit_transform(prices.reshape(-1, 1)).flatten()
            
            # Create sequences
            look_back = 30
            X, y = [], []
            for i in range(look_back, len(scaled)):
                X.append(scaled[i-look_back:i])
                y.append(scaled[i])
            
            X, y = np.array(X), np.array(y)
            
            # Train simple model
            model = MLPRegressor(hidden_layer_sizes=(50, 25), max_iter=100, random_state=42)
            model.fit(X, y)
            
            # Predict future
            future = []
            last_seq = X[-1] if len(X) > 0 else X[0]
            
            for _ in range(days):
                pred = model.predict(last_seq.reshape(1, -1))[0]
                future.append(pred)
                last_seq = np.append(last_seq[1:], pred)
            
            # Convert back
            future_prices = self.scaler.inverse_transform(
                np.array(future).reshape(-1, 1)
            ).flatten()
            
            # Generate dates
            last_date = df.index[-1]
            future_dates = []
            for i in range(1, days + 1):
                next_date = last_date + pd.Timedelta(days=i)
                future_dates.append(next_date.strftime('%Y-%m-%d'))
            
            return future_prices, future_dates
            
        except Exception as e:
            print(f"Error: {e}")
            return None

predictor = FastPredictor()

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/predict', methods=['POST'])
def predict():
    try:
        data = request.json
        ticker = data.get('ticker', 'AAPL').upper()
        days = int(data.get('days', 30))
        
        result = predictor.predict(ticker, days)
        
        if result is None:
            return jsonify({'error': 'Failed to predict'}), 400
        
        future_prices, future_dates = result
        
        # Get current price
        stock = yf.Ticker(ticker)
        current = stock.info.get('currentPrice', 0)
        
        response = {
            'ticker': ticker,
            'current_price': current,
            'predicted_price': float(future_prices[-1]),
            'change_percent': ((future_prices[-1] - current) / current * 100) if current > 0 else 0,
            'future': {
                'dates': future_dates,
                'predictions': [float(p) for p in future_prices]
            },
            'historical': {
                'dates': [],
                'actual': [],
                'predicted': []
            }
        }
        
        return jsonify(response)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    print("🚀 Fast Stock Predictor running...")
    app.run(debug=True, port=5001)