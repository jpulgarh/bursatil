// Dashboard de Acciones - JavaScript

let currentStocks = [];
let stockCharts = {};
let updateInterval = null;
let selectedStockForIndicators = null;

// Configuración de colores para Plotly
const plotlyConfig = {
    responsive: true,
    displayModeBar: true,
    modeBarButtonsToRemove: ['lasso2d', 'select2d'],
    displaylogo: false
};

const plotlyLayout = {
    paper_bgcolor: 'rgba(0, 0, 0, 0.2)',
    plot_bgcolor: 'rgba(0, 0, 0, 0.2)',
    font: {
        color: '#ffffff',
        family: 'Segoe UI, sans-serif'
    },
    margin: { t: 40, b: 40, l: 60, r: 30 },
    xaxis: {
        gridcolor: 'rgba(255, 255, 255, 0.1)',
        linecolor: 'rgba(255, 255, 255, 0.3)',
        showgrid: true
    },
    yaxis: {
        gridcolor: 'rgba(255, 255, 255, 0.1)',
        linecolor: 'rgba(255, 255, 255, 0.3)',
        showgrid: true
    },
    showlegend: true,
    legend: {
        bgcolor: 'rgba(0, 0, 0, 0.5)',
        font: { color: '#ffffff' }
    }
};

// Inicializar dashboard
document.addEventListener('DOMContentLoaded', function() {
    loadInitialStocks();
    startAutoRefresh();
});

// Cargar acciones iniciales
async function loadInitialStocks() {
    try {
        const response = await fetch('/api/stocks');
        currentStocks = await response.json();
        
        if (currentStocks.length === 0) {
            // Si no hay acciones, cargar las por defecto
            await addStock('SBUX');
            await addStock('AAL');
        } else {
            renderAllCharts();
            updateAllTickers();
        }
    } catch (error) {
        console.error('Error loading stocks:', error);
    }
}

// Renderizar todos los gráficos
function renderAllCharts() {
    const container = document.getElementById('chartsContainer');
    container.innerHTML = '';
    
    currentStocks.forEach(symbol => {
        createChartCard(symbol);
    });
    
    renderStockTickers();
}

// Crear tarjeta de gráfico
function createChartCard(symbol) {
    const container = document.getElementById('chartsContainer');
    
    const card = document.createElement('div');
    card.className = 'chart-card';
    card.id = `card-${symbol}`;
    
    card.innerHTML = `
        <div class="chart-header">
            <h3 class="chart-title">${symbol}</h3>
            <div class="chart-controls">
                <button class="btn btn-primary btn-small" onclick="openIndicatorModal('${symbol}')">📊 Indicadores</button>
                <button class="btn btn-danger btn-small" onclick="removeStock('${symbol}')">✕ Eliminar</button>
            </div>
        </div>
        <div id="plot-${symbol}" class="chart-plot"></div>
    `;
    
    container.appendChild(card);
    
    // Cargar datos del gráfico
    loadChartData(symbol);
}

// Cargar datos del gráfico
async function loadChartData(symbol) {
    try {
        const response = await fetch(`/api/stock/${symbol}/chart`);
        const data = await response.json();
        
        if (data.error) {
            console.error(data.error);
            return;
        }
        
        renderChart(symbol, data);
    } catch (error) {
        console.error(`Error loading chart data for ${symbol}:`, error);
    }
}

// Renderizar gráfico con Plotly
function renderChart(symbol, data) {
    const traces = [];
    
    // Limpiar gráficos adicionales existentes antes de renderizar
    const existingRsiPlot = document.getElementById(`plot-rsi-${symbol}`);
    if (existingRsiPlot) existingRsiPlot.remove();
    
    const existingVolumePlot = document.getElementById(`plot-volume-${symbol}`);
    if (existingVolumePlot) existingVolumePlot.remove();
    
    const existingMacdPlot = document.getElementById(`plot-macd-${symbol}`);
    if (existingMacdPlot) existingMacdPlot.remove();
    
    const existingBollingerPlot = document.getElementById(`plot-bollinger-${symbol}`);
    if (existingBollingerPlot) existingBollingerPlot.remove();
    
    // Gráfico de velas
    const candlestickTrace = {
        x: data.timestamps,
        close: data.close,
        decreasing: { line: { color: '#ef4444' } },
        high: data.high,
        increasing: { line: { color: '#22c55e' } },
        low: data.low,
        open: data.open,
        type: 'candlestick',
        name: 'Precio',
        yaxis: 'y'
    };
    traces.push(candlestickTrace);
    
    // SMA 20 (si está disponible)
    if (data.sma_20 && data.sma_20.some(v => v > 0)) {
        traces.push({
            x: data.timestamps,
            y: data.sma_20,
            type: 'scatter',
            mode: 'lines',
            name: 'SMA 20',
            line: { color: '#fbbf24', width: 2 },
            yaxis: 'y'
        });
    }
    
    // EMA 12 y 26
    if (data.ema_12 && data.ema_12.some(v => v > 0)) {
        traces.push({
            x: data.timestamps,
            y: data.ema_12,
            type: 'scatter',
            mode: 'lines',
            name: 'EMA 12',
            line: { color: '#8b5cf6', width: 2 },
            yaxis: 'y'
        });
    }
    
    if (data.ema_26 && data.ema_26.some(v => v > 0)) {
        traces.push({
            x: data.timestamps,
            y: data.ema_26,
            type: 'scatter',
            mode: 'lines',
            name: 'EMA 26',
            line: { color: '#ec4899', width: 2 },
            yaxis: 'y'
        });
    }
    
    // Bandas de Bollinger
    if (data.bb_upper && data.bb_upper.some(v => v > 0)) {
        traces.push({
            x: data.timestamps,
            y: data.bb_upper,
            type: 'scatter',
            mode: 'lines',
            name: 'BB Upper',
            line: { color: '#9ca3af', width: 1, dash: 'dash' },
            yaxis: 'y'
        });
        
        traces.push({
            x: data.timestamps,
            y: data.bb_lower,
            type: 'scatter',
            mode: 'lines',
            name: 'BB Lower',
            line: { color: '#9ca3af', width: 1, dash: 'dash' },
            yaxis: 'y'
        });
    }
    
    // Layout principal
    const layout = {
        ...plotlyLayout,
        title: `${symbol} - Precio en Tiempo Real`,
        height: 500,
        yaxis: {
            ...plotlyLayout.yaxis,
            title: 'Precio ($)'
        }
    };
    
    Plotly.newPlot(`plot-${symbol}`, traces, layout, plotlyConfig);
    
    // Crear gráfico de RSI en un subplot inferior si hay datos
    if (data.rsi && data.rsi.some(v => v > 0)) {
        const chartCard = document.getElementById(`card-${symbol}`);
        const rsiDiv = document.createElement('div');
        rsiDiv.id = `plot-rsi-${symbol}`;
        rsiDiv.style.height = '150px';
        rsiDiv.style.marginTop = '10px';
        chartCard.appendChild(rsiDiv);
        
        const rsiTrace = {
            x: data.timestamps,
            y: data.rsi,
            type: 'scatter',
            mode: 'lines',
            name: 'RSI',
            line: { color: '#3b82f6', width: 2 }
        };
        
        const rsiLayout = {
            ...plotlyLayout,
            title: 'RSI',
            height: 150,
            yaxis: {
                ...plotlyLayout.yaxis,
                title: 'RSI',
                range: [0, 100]
            },
            shapes: [
                {
                    type: 'line',
                    x0: data.timestamps[0],
                    x1: data.timestamps[data.timestamps.length - 1],
                    y0: 70,
                    y1: 70,
                    line: { color: '#ef4444', width: 1, dash: 'dash' }
                },
                {
                    type: 'line',
                    x0: data.timestamps[0],
                    x1: data.timestamps[data.timestamps.length - 1],
                    y0: 30,
                    y1: 30,
                    line: { color: '#22c55e', width: 1, dash: 'dash' }
                }
            ]
        };
        
        Plotly.newPlot(`plot-rsi-${symbol}`, [rsiTrace], rsiLayout, plotlyConfig);
    }
    
    // Crear gráfico de volumen
    if (data.volume && data.volume.some(v => v > 0)) {
        const chartCard = document.getElementById(`card-${symbol}`);
        const volumeDiv = document.createElement('div');
        volumeDiv.id = `plot-volume-${symbol}`;
        volumeDiv.style.height = '150px';
        volumeDiv.style.marginTop = '10px';
        chartCard.appendChild(volumeDiv);
        
        const colors = data.close.map((close, i) => {
            if (i === 0) return '#22c55e';
            return close >= data.close[i - 1] ? '#22c55e' : '#ef4444';
        });
        
        const volumeTrace = {
            x: data.timestamps,
            y: data.volume,
            type: 'bar',
            name: 'Volume',
            marker: { color: colors }
        };
        
        const volumeLayout = {
            ...plotlyLayout,
            title: 'Volumen',
            height: 150,
            yaxis: {
                ...plotlyLayout.yaxis,
                title: 'Volumen'
            }
        };
        
        Plotly.newPlot(`plot-volume-${symbol}`, [volumeTrace], volumeLayout, plotlyConfig);
    }
    
    stockCharts[symbol] = { traces, layout };
}

// Renderizar tickers de acciones
function renderStockTickers() {
    const container = document.getElementById('stockTickers');
    container.innerHTML = '';
    
    currentStocks.forEach(symbol => {
        const tickerItem = document.createElement('div');
        tickerItem.className = 'stock-ticker-item';
        tickerItem.id = `ticker-${symbol}`;
        tickerItem.onclick = () => scrollToChart(symbol);
        
        tickerItem.innerHTML = `
            <div class="ticker-symbol">${symbol}</div>
            <div class="ticker-price">--.--</div>
            <div class="ticker-change">--.--%</div>
            <div class="ticker-volume">Vol: --</div>
        `;
        
        container.appendChild(tickerItem);
    });
    
    updateAllTickers();
}

// Actualizar todos los tickers
async function updateAllTickers() {
    for (const symbol of currentStocks) {
        await updateTicker(symbol);
    }
    updateLastUpdateTime();
}

// Actualizar un ticker específico
async function updateTicker(symbol) {
    try {
        const response = await fetch(`/api/stock/${symbol}`);
        const data = await response.json();
        
        if (data.error) return;
        
        const tickerElement = document.getElementById(`ticker-${symbol}`);
        if (!tickerElement) return;
        
        const priceElement = tickerElement.querySelector('.ticker-price');
        const changeElement = tickerElement.querySelector('.ticker-change');
        const volumeElement = tickerElement.querySelector('.ticker-volume');
        
        priceElement.textContent = `$${data.current_price.toFixed(2)}`;
        
        const changeClass = data.change >= 0 ? 'positive' : 'negative';
        const changeSign = data.change >= 0 ? '+' : '';
        
        changeElement.className = `ticker-change ${changeClass}`;
        changeElement.textContent = `${changeSign}${data.change.toFixed(2)} (${changeSign}${data.change_percent.toFixed(2)}%)`;
        
        volumeElement.textContent = `Vol: ${formatVolume(data.volume)}`;
        
        // Actualizar clase del ticker
        tickerElement.className = `stock-ticker-item ${changeClass}`;
        
    } catch (error) {
        console.error(`Error updating ticker for ${symbol}:`, error);
    }
}

// Formatear volumen
function formatVolume(volume) {
    if (volume >= 1000000) {
        return (volume / 1000000).toFixed(2) + 'M';
    } else if (volume >= 1000) {
        return (volume / 1000).toFixed(2) + 'K';
    }
    return volume.toString();
}

// Actualizar último tiempo de actualización
function updateLastUpdateTime() {
    const now = new Date();
    const timeString = now.toLocaleTimeString('es-ES');
    document.getElementById('lastUpdate').textContent = `Actualizado: ${timeString}`;
}

// Agregar acción
async function addStock(symbol = null) {
    const input = document.getElementById('newStockSymbol');
    const stockSymbol = symbol || input.value.trim().toUpperCase();
    
    if (!stockSymbol) {
        alert('Por favor ingrese un símbolo de acción');
        return;
    }
    
    try {
        const response = await fetch('/api/stock/add', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ symbol: stockSymbol })
        });
        
        const result = await response.json();
        
        if (result.success) {
            currentStocks.push(stockSymbol);
            createChartCard(stockSymbol);
            renderStockTickers();
            input.value = '';
            
            // Scroll al nuevo gráfico
            setTimeout(() => scrollToChart(stockSymbol), 100);
        } else {
            alert(result.error || 'Error al agregar la acción');
        }
    } catch (error) {
        console.error('Error adding stock:', error);
        alert('Error al conectar con el servidor');
    }
}

// Eliminar acción
async function removeStock(symbol) {
    if (!confirm(`¿Está seguro de eliminar ${symbol} del monitoreo?`)) {
        return;
    }
    
    try {
        const response = await fetch(`/api/stock/remove/${symbol}`, {
            method: 'DELETE'
        });
        
        const result = await response.json();
        
        if (result.success) {
            currentStocks = currentStocks.filter(s => s !== symbol);
            
            // Eliminar tarjeta del gráfico
            const card = document.getElementById(`card-${symbol}`);
            if (card) card.remove();
            
            // Eliminar gráficos adicionales
            const rsiPlot = document.getElementById(`plot-rsi-${symbol}`);
            if (rsiPlot) rsiPlot.remove();
            
            const volumePlot = document.getElementById(`plot-volume-${symbol}`);
            if (volumePlot) volumePlot.remove();
            
            renderStockTickers();
            delete stockCharts[symbol];
        } else {
            alert(result.error || 'Error al eliminar la acción');
        }
    } catch (error) {
        console.error('Error removing stock:', error);
        alert('Error al conectar con el servidor');
    }
}

// Scroll al gráfico de una acción
function scrollToChart(symbol) {
    const card = document.getElementById(`card-${symbol}`);
    if (card) {
        card.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
}

// Abrir modal de indicadores
function openIndicatorModal(symbol) {
    selectedStockForIndicators = symbol;
    document.getElementById('modalStockSymbol').textContent = symbol;
    document.getElementById('indicatorModal').style.display = 'block';
}

// Cerrar modal de indicadores
function closeIndicatorModal() {
    document.getElementById('indicatorModal').style.display = 'none';
    selectedStockForIndicators = null;
}

// Aplicar indicadores (por implementar lógica avanzada)
function applyIndicators() {
    const checkboxes = document.querySelectorAll('.indicator-options input[type="checkbox"]:checked');
    const selectedIndicators = Array.from(checkboxes).map(cb => cb.value);
    
    console.log('Indicadores seleccionados para', selectedStockForIndicators, ':', selectedIndicators);
    
    // Recargar el gráfico con los indicadores seleccionados
    if (selectedStockForIndicators) {
        loadChartData(selectedStockForIndicators);
    }
    
    closeIndicatorModal();
    alert('Indicadores aplicados. Los gráficos se actualizarán automáticamente.');
}

// Refrescar todos los datos
async function refreshAllData() {
    const refreshBtn = document.getElementById('refreshBtn');
    refreshBtn.disabled = true;
    refreshBtn.textContent = '⏳ Actualizando...';
    
    await updateAllTickers();
    
    for (const symbol of currentStocks) {
        await loadChartData(symbol);
    }
    
    refreshBtn.disabled = false;
    refreshBtn.textContent = '🔄 Actualizar';
}

// Auto-refresco cada 10 segundos
function startAutoRefresh() {
    if (updateInterval) clearInterval(updateInterval);
    
    updateInterval = setInterval(async () => {
        await updateAllTickers();
        
        // Actualizar gráficos cada 30 segundos
        for (const symbol of currentStocks) {
            await loadChartData(symbol);
        }
    }, 10000); // 10 segundos
}

// Cerrar modal al hacer clic fuera
window.onclick = function(event) {
    const modal = document.getElementById('indicatorModal');
    if (event.target === modal) {
        closeIndicatorModal();
    }
}

// Manejar tecla Enter en el input de agregar acción
document.getElementById('newStockSymbol').addEventListener('keypress', function(e) {
    if (e.key === 'Enter') {
        addStock();
    }
});
