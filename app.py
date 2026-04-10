#!/usr/bin/env python3
"""
Sistema de Análisis de Acciones Bursátiles - NYSE
Similar a Lightspeed Trader pero en versión web básica
"""

from flask import Flask, render_template, jsonify, request
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import threading
import time
from typing import Dict, List, Optional

app = Flask(__name__)

# Almacenamiento de datos en memoria
stock_data_store: Dict[str, dict] = {}
data_update_running = False
update_thread: Optional[threading.Thread] = None

# Lista inicial de acciones a monitorear
DEFAULT_STOCKS = ['SBUX', 'AAL']

# Intervalo de actualización (segundos)
UPDATE_INTERVAL = 5


def calculate_rsi(prices: pd.Series, period: int = 14) -> pd.Series:
    """Calcula el índice RSI (Relative Strength Index)"""
    delta = prices.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    return rsi


def calculate_sma(prices: pd.Series, period: int = 20) -> pd.Series:
    """Calcula la media móvil simple (SMA)"""
    return prices.rolling(window=period).mean()


def calculate_ema(prices: pd.Series, period: int = 12) -> pd.Series:
    """Calcula la media móvil exponencial (EMA)"""
    return prices.ewm(span=period, adjust=False).mean()


def calculate_macd(prices: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> tuple:
    """Calcula el indicador MACD"""
    ema_fast = calculate_ema(prices, fast)
    ema_slow = calculate_ema(prices, slow)
    macd_line = ema_fast - ema_slow
    signal_line = calculate_ema(macd_line, signal)
    histogram = macd_line - signal_line
    return macd_line, signal_line, histogram


def calculate_bollinger_bands(prices: pd.Series, period: int = 20, std_dev: float = 2.0) -> tuple:
    """Calcula las bandas de Bollinger"""
    sma = calculate_sma(prices, period)
    std = prices.rolling(window=period).std()
    upper_band = sma + (std * std_dev)
    lower_band = sma - (std * std_dev)
    return upper_band, sma, lower_band


def get_stock_data(symbol: str, period: str = '1d', interval: str = '1m') -> dict:
    """Obtiene datos históricos de una acción"""
    try:
        ticker = yf.Ticker(symbol)
        df = ticker.history(period=period, interval=interval)
        
        if df.empty:
            return None
        
        # Calcular indicadores técnicos
        df['RSI'] = calculate_rsi(df['Close'])
        df['SMA_20'] = calculate_sma(df['Close'], 20)
        df['EMA_12'] = calculate_ema(df['Close'], 12)
        df['EMA_26'] = calculate_ema(df['Close'], 26)
        
        macd, signal, histogram = calculate_macd(df['Close'])
        df['MACD'] = macd
        df['MACD_Signal'] = signal
        df['MACD_Histogram'] = histogram
        
        upper, middle, lower = calculate_bollinger_bands(df['Close'])
        df['BB_Upper'] = upper
        df['BB_Middle'] = middle
        df['BB_Lower'] = lower
        
        # Obtener datos del día anterior para comparación
        prev_day = ticker.history(period='2d', interval='1d')
        prev_close = prev_day['Close'].iloc[-2] if len(prev_day) > 1 else df['Close'].iloc[0]
        
        current_price = df['Close'].iloc[-1]
        change = current_price - prev_close
        change_percent = (change / prev_close) * 100
        
        return {
            'symbol': symbol,
            'df': df,
            'current_price': current_price,
            'previous_close': prev_close,
            'change': change,
            'change_percent': change_percent,
            'volume': df['Volume'].iloc[-1],
            'timestamp': datetime.now().isoformat()
        }
    except Exception as e:
        print(f"Error getting data for {symbol}: {e}")
        return None


def update_all_stocks():
    """Función que actualiza todos los datos de acciones periódicamente"""
    global stock_data_store, data_update_running
    
    while data_update_running:
        for symbol in list(stock_data_store.keys()):
            data = get_stock_data(symbol)
            if data:
                stock_data_store[symbol] = data
        
        time.sleep(UPDATE_INTERVAL)


def start_data_updates():
    """Inicia el hilo de actualización de datos"""
    global data_update_running, update_thread
    
    if not data_update_running:
        data_update_running = True
        update_thread = threading.Thread(target=update_all_stocks, daemon=True)
        update_thread.start()


def stop_data_updates():
    """Detiene el hilo de actualización de datos"""
    global data_update_running
    data_update_running = False


@app.route('/')
def index():
    """Página principal del dashboard"""
    stocks = list(stock_data_store.keys())
    return render_template('dashboard.html', stocks=stocks)


@app.route('/api/stocks')
def get_stocks():
    """API: Obtiene la lista de acciones monitoreadas"""
    return jsonify(list(stock_data_store.keys()))


@app.route('/api/stock/<symbol>')
def get_stock_info(symbol):
    """API: Obtiene información de una acción específica"""
    symbol = symbol.upper()
    if symbol in stock_data_store:
        data = stock_data_store[symbol]
        return jsonify({
            'symbol': data['symbol'],
            'current_price': float(data['current_price']),
            'previous_close': float(data['previous_close']),
            'change': float(data['change']),
            'change_percent': float(data['change_percent']),
            'volume': int(data['volume']),
            'timestamp': data['timestamp']
        })
    return jsonify({'error': 'Stock not found'}), 404


@app.route('/api/stock/<symbol>/chart')
def get_stock_chart(symbol):
    """API: Obtiene datos para el gráfico de una acción"""
    symbol = symbol.upper()
    if symbol in stock_data_store:
        data = stock_data_store[symbol]
        df = data['df']
        
        # Convertir a formato JSON serializable
        chart_data = {
            'symbol': symbol,
            'timestamps': df.index.strftime('%Y-%m-%d %H:%M:%S').tolist(),
            'open': df['Open'].tolist(),
            'high': df['High'].tolist(),
            'low': df['Low'].tolist(),
            'close': df['Close'].tolist(),
            'volume': df['Volume'].tolist(),
            'rsi': df['RSI'].fillna(0).tolist(),
            'sma_20': df['SMA_20'].fillna(0).tolist(),
            'ema_12': df['EMA_12'].fillna(0).tolist(),
            'ema_26': df['EMA_26'].fillna(0).tolist(),
            'macd': df['MACD'].fillna(0).tolist(),
            'macd_signal': df['MACD_Signal'].fillna(0).tolist(),
            'macd_histogram': df['MACD_Histogram'].fillna(0).tolist(),
            'bb_upper': df['BB_Upper'].fillna(0).tolist(),
            'bb_middle': df['BB_Middle'].fillna(0).tolist(),
            'bb_lower': df['BB_Lower'].fillna(0).tolist()
        }
        return jsonify(chart_data)
    return jsonify({'error': 'Stock not found'}), 404


@app.route('/api/stock/add', methods=['POST'])
def add_stock():
    """API: Agrega una nueva acción al monitoreo"""
    data = request.get_json()
    symbol = data.get('symbol', '').upper()
    
    if not symbol:
        return jsonify({'error': 'Symbol required'}), 400
    
    if symbol in stock_data_store:
        return jsonify({'error': 'Stock already being monitored'}), 400
    
    stock_info = get_stock_data(symbol)
    if stock_info:
        stock_data_store[symbol] = stock_info
        return jsonify({'success': True, 'symbol': symbol})
    return jsonify({'error': 'Invalid stock symbol'}), 400


@app.route('/api/stock/remove/<symbol>', methods=['DELETE'])
def remove_stock(symbol):
    """API: Elimina una acción del monitoreo"""
    symbol = symbol.upper()
    if symbol in stock_data_store:
        del stock_data_store[symbol]
        return jsonify({'success': True})
    return jsonify({'error': 'Stock not found'}), 404


@app.route('/api/indicators')
def get_available_indicators():
    """API: Obtiene la lista de indicadores disponibles"""
    indicators = [
        {'id': 'rsi', 'name': 'RSI (Relative Strength Index)', 'description': 'Momentum oscillator'},
        {'id': 'volume', 'name': 'Volume', 'description': 'Trading volume'},
        {'id': 'sma', 'name': 'SMA (Simple Moving Average)', 'description': '20-period SMA'},
        {'id': 'ema', 'name': 'EMA (Exponential Moving Average)', 'description': '12 and 26-period EMA'},
        {'id': 'macd', 'name': 'MACD', 'description': 'Moving Average Convergence Divergence'},
        {'id': 'bollinger', 'name': 'Bollinger Bands', 'description': 'Volatility bands'}
    ]
    return jsonify(indicators)


def initialize_stocks():
    """Inicializa las acciones por defecto"""
    global stock_data_store
    
    for symbol in DEFAULT_STOCKS:
        data = get_stock_data(symbol)
        if data:
            stock_data_store[symbol] = data
            print(f"✓ Initialized {symbol}: ${data['current_price']:.2f}")
        else:
            print(f"✗ Failed to initialize {symbol}")


if __name__ == '__main__':
    print("=" * 60)
    print("Sistema de Análisis de Acciones Bursátiles - NYSE")
    print("=" * 60)
    print("\nIniciando sistema...")
    
    # Inicializar acciones por defecto
    initialize_stocks()
    
    # Iniciar actualizaciones automáticas
    start_data_updates()
    print(f"\n✓ Actualización automática iniciada (cada {UPDATE_INTERVAL}s)")
    print("\nAccediendo al dashboard en: http://localhost:5000")
    print("\nPresiona Ctrl+C para detener el servidor\n")
    
    try:
        app.run(debug=True, host='0.0.0.0', port=5000, use_reloader=False)
    except KeyboardInterrupt:
        print("\nDeteniendo sistema...")
        stop_data_updates()
        print("Sistema detenido.")
