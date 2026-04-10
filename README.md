# Sistema de Análisis de Acciones Bursátiles - NYSE

Un sistema web similar a Lightspeed Trader pero en versión básica, diseñado para visualizar y analizar acciones de la bolsa de Nueva York en tiempo real.

## Características Principales

### 📊 Visualización en Tiempo Real
- **Gráficos de velas** con datos actualizados cada 5 segundos
- **Panel lateral** con cotizaciones en vivo
- **Indicadores de color**: Verde para ganancias, Rojo para pérdidas

### 📈 Indicadores Técnicos Incluidos
- **RSI** (Relative Strength Index) - Oscilador de momento
- **Volume** - Volumen de trading
- **SMA** (Simple Moving Average) - Media móvil simple de 20 períodos
- **EMA** (Exponential Moving Average) - Medias móviles exponenciales de 12 y 26 períodos
- **MACD** (Moving Average Convergence Divergence)
- **Bandas de Bollinger** - Bandas de volatilidad

### 🎯 Funcionalidades
- Agregar nuevas acciones dinámicamente
- Eliminar acciones del monitoreo
- Actualización automática cada 10 segundos
- Interfaz responsive y moderna
- Múltiples gráficos simultáneos

## Acciones por Defecto
- **SBUX** - Starbucks Corporation
- **AAL** - American Airlines Group Inc.

## Requisitos

- Python 3.8+
- Flask
- yfinance
- Plotly
- Pandas
- NumPy

## Instalación

```bash
# Instalar dependencias
pip install flask yfinance plotly pandas numpy websocket-client requests
```

## Uso

```bash
# Ejecutar el servidor
python app.py
```

El sistema se iniciará en: **http://localhost:5000**

## Estructura del Proyecto

```
/workspace/
├── app.py                 # Backend Flask con APIs y lógica de datos
├── templates/
│   └── dashboard.html     # Plantilla HTML principal
├── static/
│   ├── css/
│   │   └── style.css      # Estilos del dashboard
│   └── js/
│       └── dashboard.js   # Lógica frontend y gráficos
└── README.md              # Este archivo
```

## APIs Disponibles

| Endpoint | Método | Descripción |
|----------|--------|-------------|
| `/api/stocks` | GET | Lista de acciones monitoreadas |
| `/api/stock/<symbol>` | GET | Información de una acción específica |
| `/api/stock/<symbol>/chart` | GET | Datos para gráfico de una acción |
| `/api/stock/add` | POST | Agregar nueva acción |
| `/api/stock/remove/<symbol>` | DELETE | Eliminar acción del monitoreo |
| `/api/indicators` | GET | Lista de indicadores disponibles |

## Capturas de Pantalla

El dashboard incluye:
1. **Header**: Título y botón de actualización manual
2. **Panel de agregación**: Input para agregar nuevas acciones
3. **Sidebar lateral**: Cotizaciones en tiempo real con colores (verde/rojo)
4. **Área principal**: Gráficos de velas con indicadores técnicos
5. **Sub-gráficos**: RSI y Volume debajo de cada gráfico principal

## Notas Importantes

- Los datos son obtenidos de Yahoo Finance (pueden tener 15 minutos de retraso)
- El sistema funciona durante el horario de mercado de NYSE (9:30 AM - 4:00 PM ET)
- Fuera del horario de mercado, los datos pueden no actualizarse frecuentemente
- Para uso en producción, considere usar una API de pago para datos en tiempo real

## Tecnologías Utilizadas

- **Backend**: Flask (Python)
- **Frontend**: HTML5, CSS3, JavaScript Vanilla
- **Gráficos**: Plotly.js
- **Datos**: yfinance (Yahoo Finance API)
- **Estilos**: CSS personalizado con diseño moderno

## Autor

Sistema desarrollado para análisis bursátil básico inspirado en plataformas profesionales como Lightspeed Trader.

## Licencia

MIT License
