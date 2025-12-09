"""
STOCK PRICE PREDICTOR - WITH INR SUPPORT
Added currency conversion and better date handling
"""
from flask import Flask, render_template, request, jsonify
import os
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import warnings
import traceback
import yfinance as yf
from sklearn.preprocessing import MinMaxScaler
from sklearn.neural_network import MLPRegressor
import requests

warnings.filterwarnings('ignore')

app = Flask(__name__)
app.config['SECRET_KEY'] = 'stock-predict-inr-2024'

# ========== CURRENCY CONVERSION ==========
class CurrencyConverter:
    def __init__(self):
        self.usd_to_inr = 83.0  # Default rate
        self.last_updated = None
        self.cache_duration = 3600  # 1 hour
    
    def get_exchange_rate(self):
        """Get current USD to INR exchange rate"""
        try:
            # Check cache
            if self.last_updated and (datetime.now() - self.last_updated).seconds < self.cache_duration:
                return self.usd_to_inr
            
            # Try multiple APIs
            apis = [
                'https://api.exchangerate-api.com/v4/latest/USD',
                'https://api.frankfurter.app/latest?from=USD&to=INR',
                'https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@latest/v1/currencies/usd.json'
            ]
            
            for api_url in apis:
                try:
                    response = requests.get(api_url, timeout=5)
                    if response.status_code == 200:
                        data = response.json()
                        
                        if 'rates' in data and 'INR' in data['rates']:
                            self.usd_to_inr = data['rates']['INR']
                        elif 'usd' in data and 'inr' in data['usd']:
                            self.usd_to_inr = data['usd']['inr']
                        elif 'INR' in data:
                            self.usd_to_inr = data['INR']
                        
                        if self.usd_to_inr:
                            self.last_updated = datetime.now()
                            print(f"✅ Updated USD to INR rate: {self.usd_to_inr}")
                            return self.usd_to_inr
                except:
                    continue
            
            # Fallback to default
            print(f"⚠ Using default USD to INR rate: {self.usd_to_inr}")
            return self.usd_to_inr
            
        except Exception as e:
            print(f"❌ Exchange rate error: {e}")
            return self.usd_to_inr
    
    def convert_to_inr(self, usd_amount):
        """Convert USD to INR"""
        rate = self.get_exchange_rate()
        return usd_amount * rate

currency_converter = CurrencyConverter()

# ========== SIMPLE PREDICTOR ==========
class SimpleStockPredictor:
    def __init__(self):
        self.scaler = MinMaxScaler()
        self.cache = {}
    
    def get_stock_data(self, ticker):
        """Get stock data with proper date handling"""
        try:
            # Check cache
            if ticker in self.cache:
                cached_time, df = self.cache[ticker]
                if (datetime.now() - cached_time).seconds < 300:
                    return df
            
            print(f"📥 Fetching {ticker}...")
            
            # Use today's date as end date
            end_date = datetime.now()
            start_date = end_date - timedelta(days=400)  # ~13 months for better data
            
            # Download with proper date format
            df = yf.download(
                ticker, 
                start=start_date.strftime('%Y-%m-%d'),
                end=end_date.strftime('%Y-%m-%d'),
                progress=False,
                auto_adjust=True
            )
            
            if df.empty or len(df) < 50:
                # Try with just period
                stock = yf.Ticker(ticker)
                df = stock.history(period="1y", auto_adjust=True)
            
            if not df.empty:
                # Ensure proper date index
                if not isinstance(df.index, pd.DatetimeIndex):
                    df.index = pd.to_datetime(df.index)
                
                # Remove weekends if they exist
                df = df[df.index.dayofweek < 5]
                
                self.cache[ticker] = (datetime.now(), df)
                print(f"✅ Got {len(df)} trading days for {ticker}")
                return df
            
            print(f"❌ No data for {ticker}")
            return pd.DataFrame()
            
        except Exception as e:
            print(f"❌ Error fetching {ticker}: {e}")
            return pd.DataFrame()
    
    def predict(self, ticker, days=30):
        """Predict with proper date handling"""
        try:
            df = self.get_stock_data(ticker)
            
            if df.empty or len(df) < 50:
                return None
            
            # Use only Close prices
            prices = df['Close'].values.reshape(-1, 1)
            
            # Scale
            scaled = self.scaler.fit_transform(prices).flatten()
            
            # Create sequences
            look_back = 30
            X, y = [], []
            for i in range(look_back, len(scaled)):
                X.append(scaled[i-look_back:i])
                y.append(scaled[i])
            
            if len(X) < 20:
                return None
            
            X, y = np.array(X), np.array(y)
            
            # Simple MLP model
            model = MLPRegressor(
                hidden_layer_sizes=(50, 25),
                max_iter=100,
                random_state=42,
                early_stopping=True
            )
            
            # Train
            model.fit(X, y)
            
            # Future predictions
            future = []
            last_seq = X[-1]
            
            for _ in range(days):
                pred = model.predict(last_seq.reshape(1, -1))[0]
                future.append(pred)
                last_seq = np.append(last_seq[1:], pred)
            
            # Convert back
            future_prices = self.scaler.inverse_transform(
                np.array(future).reshape(-1, 1)
            ).flatten()
            
            # Historical predictions
            hist_pred = model.predict(X[-60:]) if len(X) >= 60 else model.predict(X)
            hist_prices = self.scaler.inverse_transform(
                hist_pred.reshape(-1, 1)
            ).flatten()
            
            actual_prices = prices[-len(hist_prices):].flatten()
            
            # Get dates - ensure proper formatting
            dates = df.index.tolist()
            hist_dates = []
            if len(dates) >= len(hist_prices):
                start_idx = len(dates) - len(hist_prices)
                hist_dates = [d.strftime('%Y-%m-%d') for d in dates[start_idx:]]
            
            # Generate future dates (only business days)
            future_dates = []
            if len(dates) > 0:
                last_date = pd.Timestamp(dates[-1])
                date_count = 0
                while len(future_dates) < days:
                    next_date = last_date + pd.Timedelta(days=date_count + 1)
                    # Skip weekends
                    if next_date.weekday() < 5:  # Monday=0, Friday=4
                        future_dates.append(next_date.strftime('%Y-%m-%d'))
                    date_count += 1
                    # Safety break
                    if date_count > days * 2:
                        break
            
            # Get current price
            try:
                stock = yf.Ticker(ticker)
                info = stock.info
                current_price = info.get('currentPrice', 0)
                if current_price == 0:
                    current_price = info.get('regularMarketPrice', 0)
                if current_price == 0:
                    current_price = float(prices[-1])
                
                # Get currency
                currency = info.get('currency', 'USD')
            except:
                current_price = float(prices[-1]) if len(prices) > 0 else 0
                currency = 'USD'
            
            return {
                'future_prices': future_prices,
                'future_dates': future_dates,
                'hist_prices': hist_prices,
                'actual_prices': actual_prices,
                'hist_dates': hist_dates,
                'current_price': float(current_price),
                'last_price': float(prices[-1]) if len(prices) > 0 else current_price,
                'currency': currency
            }
            
        except Exception as e:
            print(f"❌ Prediction error: {e}")
            traceback.print_exc()
            return None

predictor = SimpleStockPredictor()

# ========== ROUTES ==========
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/predict', methods=['POST'])
def predict():
    """Prediction with currency conversion"""
    start_time = datetime.now()
    
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No data received'}), 400
        
        ticker = data.get('ticker', 'AAPL').strip().upper()
        days = int(data.get('days', 30))
        days = min(max(days, 7), 90)
        show_inr = data.get('show_inr', True)  # Default to INR for India
        
        print(f"\n📈 Predicting {ticker} for {days} days...")
        
        result = predictor.predict(ticker, days)
        
        if result is None:
            return jsonify({
                'success': False,
                'error': f'Could not predict {ticker}. Try AAPL, TSLA, GOOGL.',
                'ticker': ticker
            }), 400
        
        # Calculate change
        current_price = result['current_price']
        predicted_price = float(result['future_prices'][-1])
        change_percent = ((predicted_price - current_price) / current_price * 100) if current_price > 0 else 0
        
        # Currency conversion
        currency = result.get('currency', 'USD')
        exchange_rate = currency_converter.get_exchange_rate()
        
        # Prepare response
        response = {
            'success': True,
            'ticker': ticker,
            'currency': currency,
            'current_price': round(current_price, 2),
            'predicted_price': round(predicted_price, 2),
            'change_percent': round(change_percent, 2),
            'processing_time': round((datetime.now() - start_time).total_seconds(), 2),
            'exchange_rate': round(exchange_rate, 2),
            'inr_prices': {
                'current': round(currency_converter.convert_to_inr(current_price), 2),
                'predicted': round(currency_converter.convert_to_inr(predicted_price), 2)
            },
            'future': {
                'dates': result['future_dates'],
                'predictions': [round(float(p), 2) for p in result['future_prices']],
                'predictions_inr': [round(currency_converter.convert_to_inr(float(p)), 2) for p in result['future_prices']]
            },
            'historical': {
                'dates': result['hist_dates'][-60:],  # Last 60 days
                'actual': [round(float(p), 2) for p in result['actual_prices'][-60:]],
                'predicted': [round(float(p), 2) for p in result['hist_prices'][-60:]],
                'actual_inr': [round(currency_converter.convert_to_inr(float(p)), 2) for p in result['actual_prices'][-60:]],
                'predicted_inr': [round(currency_converter.convert_to_inr(float(p)), 2) for p in result['hist_prices'][-60:]]
            },
            'last_price': round(result['last_price'], 2)
        }
        
        print(f"✅ {ticker}: ${current_price:.2f} → ${predicted_price:.2f} ({change_percent:+.2f}%)")
        print(f"💱 Exchange rate: 1 USD = {exchange_rate:.2f} INR")
        print(f"⏱️  Time: {response['processing_time']}s")
        
        return jsonify(response)
        
    except Exception as e:
        print(f"❌ Server error: {e}")
        return jsonify({
            'success': False,
            'error': f'Server error: {str(e)}',
            'ticker': ticker if 'ticker' in locals() else 'UNKNOWN'
        }), 500

@app.route('/stock-info/<ticker>')
def stock_info(ticker):
    """Get stock info with INR conversion"""
    try:
        ticker = ticker.upper()
        current_price = 0
        currency = 'USD'
        
        try:
            stock = yf.Ticker(ticker)
            info = stock.info
            
            # Get price
            price_fields = ['currentPrice', 'regularMarketPrice', 'previousClose', 'open']
            for field in price_fields:
                if field in info and info[field]:
                    current_price = info[field]
                    break
            
            currency = info.get('currency', 'USD')
            
            # Get INR conversion
            exchange_rate = currency_converter.get_exchange_rate()
            inr_price = currency_converter.convert_to_inr(current_price)
            
            return jsonify({
                'name': info.get('longName', ticker),
                'current_price': current_price,
                'currency': currency,
                'inr_price': round(inr_price, 2),
                'exchange_rate': round(exchange_rate, 2),
                'sector': info.get('sector', 'N/A'),
                'market_cap': info.get('marketCap', 0),
                'pe_ratio': info.get('trailingPE', 0),
                'volume': info.get('volume', 0)
            })
            
        except:
            # Fallback
            df = yf.download(ticker, period='1d', progress=False)
            if not df.empty:
                current_price = float(df['Close'].iloc[-1])
                inr_price = currency_converter.convert_to_inr(current_price)
            
            return jsonify({
                'name': ticker,
                'current_price': current_price,
                'currency': 'USD',
                'inr_price': round(inr_price, 2),
                'exchange_rate': round(currency_converter.get_exchange_rate(), 2),
                'sector': 'N/A',
                'market_cap': 0,
                'pe_ratio': 0,
                'volume': 0
            })
            
    except Exception as e:
        print(f"Stock info error: {e}")
        return jsonify({
            'name': ticker,
            'current_price': 0,
            'currency': 'USD',
            'inr_price': 0,
            'exchange_rate': 83.0,
            'sector': 'N/A',
            'market_cap': 0,
            'pe_ratio': 0,
            'volume': 0
        })

@app.route('/exchange-rate')
def get_exchange_rate():
    """Get current exchange rate"""
    rate = currency_converter.get_exchange_rate()
    return jsonify({
        'usd_to_inr': rate,
        'updated': currency_converter.last_updated.strftime('%Y-%m-%d %H:%M:%S') if currency_converter.last_updated else None
    })

@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(e):
    return jsonify({'error': 'Internal server error'}), 500

# ========== STARTUP ==========
if __name__ == '__main__':
    print("\n" + "="*60)
    print("🇮🇳 STOCK PREDICTOR - WITH INR SUPPORT")
    print("="*60)
    print("✅ Real-time USD to INR conversion")
    print("✅ Proper business day date handling")
    print("✅ Dual currency display (USD/INR)")
    print("✅ Calendar-ready date formats")
    print("="*60)
    print("🌐 Starting server: http://localhost:5000")
    print("💡 Try: AAPL, TSLA, RELIANCE.NS, TCS.NS")
    print("="*60 + "\n")
    
    # Get initial exchange rate
    rate = currency_converter.get_exchange_rate()
    print(f"💱 Initial exchange rate: 1 USD = {rate:.2f} INR\n")
    
    app.run(debug=True, host='127.0.0.1', port=5000, use_reloader=False)