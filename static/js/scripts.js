/**
 * STOCK PREDICTOR - WITH DUAL CURRENCY SUPPORT
 */

// Global state
let showINR = true;
let exchangeRate = 83.0;
let lastPredictionData = null;

// DOM Elements
const stockInput = document.getElementById('stockInput');
const daysInput = document.getElementById('daysInput');
const predictBtn = document.getElementById('predictBtn');
const stockInfo = document.getElementById('stockInfo');
const loading = document.getElementById('loading');
const results = document.getElementById('results');

// Initialize
document.addEventListener('DOMContentLoaded', function() {
    console.log("✅ Stock Predictor loaded with INR support");
    
    // Load default stock info
    setTimeout(() => {
        if (typeof window.loadStockInfo === 'function') {
            window.loadStockInfo('AAPL');
        }
    }, 500);
    
    // Get exchange rate
    updateExchangeRate();
    
    // Currency switch listener
    const currencySwitch = document.getElementById('currencySwitch');
    if (currencySwitch) {
        currencySwitch.addEventListener('change', function() {
            showINR = this.checked;
            updateCurrencyDisplay();
            
            // Refresh results
            if (lastPredictionData) {
                displayResults(lastPredictionData);
            }
        });
    }
});

// Update exchange rate
async function updateExchangeRate() {
    try {
        const response = await fetch('/exchange-rate');
        const data = await response.json();
        exchangeRate = data.usd_to_inr || 83.0;
        console.log(`💱 Exchange rate: 1 USD = ₹${exchangeRate}`);
    } catch (error) {
        console.log('Using default exchange rate');
    }
}

// Update currency display
function updateCurrencyDisplay() {
    const display = document.getElementById('currencyDisplay');
    if (display) {
        display.textContent = showINR ? 'Showing: Indian Rupee (₹)' : 'Showing: US Dollars ($)';
    }
}

// Predict button click handler
predictBtn.addEventListener('click', async function() {
    const ticker = stockInput.value.trim().toUpperCase();
    const days = parseInt(daysInput.value);
    
    if (!ticker) {
        alert('⚠ Please enter a stock symbol (e.g., AAPL, RELIANCE.NS, TCS.NS)');
        return;
    }
    
    if (days < 1 || days > 90) {
        alert('⚠ Please enter days between 1 and 90');
        return;
    }
    
    // Show loading
    loading.style.display = 'block';
    results.style.display = 'none';
    
    // Disable button
    predictBtn.disabled = true;
    predictBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Predicting...';
    
    try {
        console.log(`📈 Predicting ${ticker} for ${days} days...`);
        
        // Make prediction request
        const response = await fetch('/predict', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
                ticker: ticker,
                days: days,
                show_inr: showINR
            })
        });
        
        const data = await response.json();
        
        console.log("Prediction response:", data);
        
        if (!data.success) {
            throw new Error(data.error || 'Prediction failed');
        }
        
        // Store data
        lastPredictionData = data;
        
        // Hide loading
        loading.style.display = 'none';
        
        // Display results
        displayResults(data);
        
    } catch (error) {
        loading.style.display = 'none';
        alert('❌ ' + error.message);
        console.error('Prediction error:', error);
    } finally {
        // Re-enable button
        predictBtn.disabled = false;
        predictBtn.innerHTML = '<i class="fas fa-bolt"></i> Generate Prediction';
    }
});

// Display prediction results with dual currency
function displayResults(data) {
    console.log("Displaying results with currency:", showINR ? "INR" : "USD");
    
    // Clear previous results
    results.innerHTML = '';
    
    // Create container
    const container = document.createElement('div');
    container.className = 'charts-container';
    
    // 1. Prediction Summary with dual currency
    const summary = createPredictionSummary(data);
    container.appendChild(summary);
    
    // 2. Historical Chart
    const historicalChart = createHistoricalChart(data);
    if (historicalChart) container.appendChild(historicalChart);
    
    // 3. Future Chart
    const futureChart = createFutureChart(data);
    if (futureChart) container.appendChild(futureChart);
    
    results.appendChild(container);
    results.style.display = 'block';
    
    // Scroll to results
    setTimeout(() => {
        results.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }, 100);
}

// Create prediction summary with dual currency
function createPredictionSummary(data) {
    const changePercent = data.change_percent || 0;
    const changeClass = changePercent >= 0 ? 'change-positive' : 'change-negative';
    const changeIcon = changePercent >= 0 ? 'fa-arrow-up' : 'fa-arrow-down';
    const changeSign = changePercent >= 0 ? '+' : '';
    
    // Get prices based on currency preference
    const currentPrice = showINR ? 
        (data.inr_prices?.current || data.current_price * exchangeRate) : 
        data.current_price;
    
    const predictedPrice = showINR ? 
        (data.inr_prices?.predicted || data.predicted_price * exchangeRate) : 
        data.predicted_price;
    
    const currencySymbol = showINR ? '₹' : '$';
    
    const summaryDiv = document.createElement('div');
    summaryDiv.className = 'prediction-summary';
    
    summaryDiv.innerHTML = `
        <div class="summary-item">
            <h4>Current Price</h4>
            <div class="summary-value">${currencySymbol}${currentPrice.toFixed(2)}</div>
            <div class="dual-currency">
                <small>$${data.current_price.toFixed(2)}</small>
                <small>₹${(data.inr_prices?.current || data.current_price * exchangeRate).toFixed(2)}</small>
            </div>
        </div>
        <div class="summary-item">
            <h4>Predicted Price</h4>
            <div class="summary-value">${currencySymbol}${predictedPrice.toFixed(2)}</div>
            <div class="dual-currency">
                <small>$${data.predicted_price.toFixed(2)}</small>
                <small>₹${(data.inr_prices?.predicted || data.predicted_price * exchangeRate).toFixed(2)}</small>
            </div>
        </div>
        <div class="summary-item">
            <h4>Expected Change</h4>
            <div class="summary-value ${changeClass}">
                <i class="fas ${changeIcon}"></i>
                ${changeSign}${Math.abs(changePercent).toFixed(2)}%
            </div>
            <p>Based on AI analysis</p>
        </div>
        <div class="summary-item">
            <h4>Exchange Rate</h4>
            <div class="summary-value" style="color: #4361ee;">
                1 USD = ₹${data.exchange_rate?.toFixed(2) || exchangeRate.toFixed(2)}
            </div>
            <p>Real-time conversion</p>
        </div>
    `;
    
    return summaryDiv;
}

// Create historical chart with currency option
function createHistoricalChart(data) {
    const historical = data.historical || { dates: [], actual: [], predicted: [] };
    
    if (historical.dates.length === 0) {
        console.warn("No historical data available");
        return null;
    }
    
    // Get prices based on currency
    let actualPrices, predictedPrices;
    let yaxisTitle;
    
    if (showINR) {
        actualPrices = historical.actual_inr || historical.actual.map(p => p * exchangeRate);
        predictedPrices = historical.predicted_inr || historical.predicted.map(p => p * exchangeRate);
        yaxisTitle = 'Price (₹)';
    } else {
        actualPrices = historical.actual;
        predictedPrices = historical.predicted;
        yaxisTitle = 'Price ($)';
    }
    
    // Limit to reasonable number of points
    const maxPoints = 60;
    const startIdx = Math.max(0, historical.dates.length - maxPoints);
    const dates = historical.dates.slice(startIdx);
    const actual = actualPrices.slice(startIdx);
    const predicted = predictedPrices.slice(startIdx);
    
    const trace1 = {
        x: dates,
        y: actual,
        type: 'scatter',
        mode: 'lines',
        name: 'Actual Price',
        line: { color: '#4361ee', width: 3 }
    };
    
    const trace2 = {
        x: dates,
        y: predicted,
        type: 'scatter',
        mode: 'lines',
        name: 'Model Prediction',
        line: { color: '#f72585', width: 3, dash: 'dash' }
    };
    
    const layout = {
        title: `Historical vs Predicted - ${data.ticker}`,
        xaxis: { 
            title: 'Date', 
            tickangle: 45,
            type: 'date',
            tickformat: '%b %d'
        },
        yaxis: { 
            title: yaxisTitle, 
            tickformat: showINR ? '₹.2f' : '$.2f'
        },
        plot_bgcolor: 'white',
        paper_bgcolor: 'white',
        font: { family: 'Inter, sans-serif' },
        legend: { orientation: 'h', y: -0.3 },
        margin: { t: 50, b: 120, l: 60, r: 40 }
    };
    
    const chartDiv = document.createElement('div');
    chartDiv.className = 'chart-card';
    chartDiv.innerHTML = `
        <h3><i class="fas fa-chart-line"></i> Model Performance (${showINR ? 'INR' : 'USD'})</h3>
        <div class="chart-wrapper" id="historicalChart"></div>
    `;
    
    setTimeout(() => {
        try {
            Plotly.newPlot('historicalChart', [trace1, trace2], layout, {
                responsive: true,
                displayModeBar: true,
                displaylogo: false
            });
        } catch (e) {
            console.error("Chart error:", e);
        }
    }, 100);
    
    return chartDiv;
}

// Create future predictions chart
function createFutureChart(data) {
    const future = data.future || { dates: [], predictions: [] };
    
    if (future.dates.length === 0) {
        console.warn("No future data available");
        return null;
    }
    
    // Get prices based on currency
    let prices;
    let yaxisTitle;
    
    if (showINR) {
        prices = future.predictions_inr || future.predictions.map(p => p * exchangeRate);
        yaxisTitle = 'Predicted Price (₹)';
    } else {
        prices = future.predictions;
        yaxisTitle = 'Predicted Price ($)';
    }
    
    // Add today as starting point
    const today = new Date().toISOString().split('T')[0];
    const allDates = [today, ...future.dates];
    const allPrices = [showINR ? 
        (data.inr_prices?.current || data.current_price * exchangeRate) : 
        data.current_price, ...prices];
    
    const trace = {
        x: allDates,
        y: allPrices,
        type: 'scatter',
        mode: 'lines+markers',
        name: 'Price Forecast',
        line: { color: '#28a745', width: 3 },
        marker: { size: 6, color: '#28a745' },
        fill: 'tozeroy',
        fillcolor: 'rgba(40, 167, 69, 0.1)'
    };
    
    const layout = {
        title: `${future.dates.length}-Day Forecast - ${data.ticker}`,
        xaxis: { 
            title: 'Date', 
            tickangle: 45,
            type: 'date',
            tickformat: '%b %d'
        },
        yaxis: { 
            title: yaxisTitle, 
            tickformat: showINR ? '₹.2f' : '$.2f'
        },
        plot_bgcolor: 'white',
        paper_bgcolor: 'white',
        font: { family: 'Inter, sans-serif' },
        margin: { t: 50, b: 120, l: 60, r: 40 },
        shapes: [{
            type: 'line',
            x0: today,
            x1: today,
            y0: Math.min(...allPrices) * 0.95,
            y1: Math.max(...allPrices) * 1.05,
            line: { color: 'rgba(0,0,0,0.3)', width: 2, dash: 'dash' }
        }],
        annotations: [{
            x: today,
            y: Math.max(...allPrices) * 1.02,
            text: 'Today',
            showarrow: false,
            font: { size: 12, color: 'rgba(0,0,0,0.7)' }
        }]
    };
    
    const chartDiv = document.createElement('div');
    chartDiv.className = 'chart-card';
    chartDiv.innerHTML = `
        <h3><i class="fas fa-crystal-ball"></i> Future Forecast (${showINR ? 'INR' : 'USD'})</h3>
        <div class="chart-wrapper" id="futureChart"></div>
    `;
    
    setTimeout(() => {
        try {
            Plotly.newPlot('futureChart', [trace], layout, {
                responsive: true,
                displayModeBar: true,
                displaylogo: false
            });
        } catch (e) {
            console.error("Chart error:", e);
        }
    }, 100);
    
    return chartDiv;
}

// Helper: Format date for display
function formatDate(dateStr) {
    const date = new Date(dateStr);
    return date.toLocaleDateString('en-US', { 
        month: 'short', 
        day: 'numeric',
        year: 'numeric'
    });
}

// Make variables global for HTML
window.showINR = showINR;
window.exchangeRate = exchangeRate;
window.lastPredictionData = lastPredictionData;