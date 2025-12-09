# 📈 **StockPredict AI — Intelligent Stock Price Forecasting System**

> *AI-powered stock price forecasting using LSTM neural networks and real-time financial data.*

---

## 🚀 Project Overview

**StockPredict AI** is a web-based stock market prediction platform that uses advanced **LSTM (Long Short-Term Memory) neural networks** to forecast future stock prices based on historical market data.

Built with **Flask** and designed with a responsive modern UI, this project demonstrates how Artificial Intelligence can be applied to real-world financial markets for smarter investment insights.

---

## 🧠 How It Works

1. Fetches real-time stock data using **Yahoo Finance API**
2. Normalizes and preprocesses historical price data
3. Generates time-series training sequences
4. Uses LSTM deep learning model for prediction
5. Visualizes results with interactive graphs in the browser

---

## ⚙️ Technical Architecture

### 🔹 Backend (Python + Flask)

* REST API built with Flask
* LSTM model built using TensorFlow/Keras
* Uses scikit-learn for data preprocessing
* Handles model caching for faster predictions

### 🔹 Machine Learning

* Time-series forecasting using LSTM
* Optimized architecture for performance

  * Reduced model layers
  * Faster training time
  * Cached predictions
* MinMaxScaler normalization
* Sequential dataset formation

### 🔹 Frontend

* HTML, CSS, JavaScript
* Interactive charts with **Plotly.js**
* Date selection using **Flatpickr**
* Dual-currency support (USD ⇄ INR)
* Fully responsive modern UI

---

## ✨ Key Features

✅ AI-based stock price forecasting
✅ Real-time stock data fetching
✅ Interactive visual charts
✅ USD to INR currency conversion
✅ Date selection using calendar picker
✅ Caching system for fast responses
✅ Clean and responsive UI
✅ Business-day handling (skips weekends)

---

## 📊 Performance

* Prediction time: **3–5 seconds**
* Cache hits: **1–2 seconds**
* Accuracy range: **~80–90% (varies by stock & market conditions)**

> ⚠ Accuracy depends on market behavior and historical patterns. This tool is for educational and analytical use — not guaranteed financial advice.

---

## 🧪 Use Cases

* Students learning AI in finance
* Data science and ML practice project
* Concept demonstration for investors
* Portfolio project for developers
* Fintech application prototype

---

## 🛠 Tech Stack

### Backend

* Python
* Flask
* TensorFlow / Keras
* scikit-learn

### Frontend

* HTML5
* CSS3
* JavaScript
* Plotly.js
* Flatpickr

### Data & APIs

* Yahoo Finance (yfinance)
* Currency conversion API

---

## 🖥️ Installation & Setup

### Step 1: Clone the repo

```bash
git clone https://github.com/Kushal-29/stock_predictor.git
cd stock_predictor
```

### Step 2: Create virtual environment

```bash
python -m venv venv
venv\Scripts\activate
```

### Step 3: Install dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Run the server

```bash
python app.py
```

Open browser and go to:

```
http://127.0.0.1:5000
```

---

## 📁 Project Structure

```
stock_predictor/
│
├── app.py
├── models/
├── utils/
├── templates/
├── static/
├── requirements.txt
├── Procfile
└── README.md
```

---

## 🙌 Author

**Kushal K**
Aspiring AI & Software Engineer

GitHub: [https://github.com/Kushal-29](https://github.com/Kushal-29)

---

## ⚠️ Disclaimer

This project is built for **educational and demonstration purposes only**.
Predicted results should not be used as financial advice.

