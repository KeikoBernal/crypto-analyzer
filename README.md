```markdown
# Crypto Analyzer - Sistema de Análisis de Criptomonedas

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![Pandas](https://img.shields.io/badge/Pandas-1.5+-green.svg)
![Matplotlib](https://img.shields.io/badge/Matplotlib-3.7+-orange.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

Sistema completo de análisis de criptomonedas con interfaz gráfica y versión consola, que permite analizar tendencias, predecir precios y tomar decisiones de inversión basadas en datos históricos.

## 📋 Características Principales

### 🔍 Análisis Avanzado
- **Extracción de tendencias** usando algoritmos de regresión lineal
- **Predicción de precios** con múltiples métodos combinados
- **Indicadores técnicos** (medias móviles, RSI simplificado, volatilidad)
- **Toma de decisiones** automatizada con sistema de puntuación

### 📊 Visualización
- **Interfaz gráfica moderna** con tkinter
- **Gráficos interactivos** (precio histórico, velas, volumen, distribución)
- **Múltiples tipos de gráficos** en tiempo real
- **Exportación de gráficos** a PNG, JPG, PDF

### 📁 Gestión de Datos
- **Importación de archivos CSV** en formato europeo (dd.mm.yyyy)
- **Limpieza automática** de datos y detección de outliers
- **Conversión inteligente** de formatos numéricos
- **Gestión múltiple** de criptomonedas

### 💾 Exportación
- **Exportación a PDF** con todos los gráficos incluidos
- **Formatos múltiples**: CSV, JSON, TXT
- **Informes profesionales** con análisis completo
- **Imágenes de alta calidad** de gráficos

## 🚀 Instalación Rápida

### Requisitos Previos
- Python 3.8 o superior
- pip (gestor de paquetes de Python)

### Instalación en Windows/Mac/Linux

1. **Clonar repositorio:**
```bash
git clone https://github.com/tu-usuario/crypto-analyzer.git
cd crypto-analyzer
```

2. **Instalar dependencias:**
```bash
pip install -r requirements.txt
```

3. **Ejecutar aplicación:**
```bash
# Versión GUI (recomendada)
python main_gui.py

# Versión consola
python main.py
```

## 🎯 Uso del Sistema

### 1. Preparación de Datos
1. Crear carpeta `data/` en el proyecto
2. Subir archivos CSV con formato:
   - Fecha: `dd.mm.yyyy`
   - Columnas: `Date, Open, High, Low, Close, Volume, Change`
   - Ejemplo: `Bitcoin.csv`

### 2. Interfaz Gráfica (GUI)
```
1. 📁 Subir archivos CSV desde el panel izquierdo
2. 📊 Seleccionar criptomonedas a analizar
3. 📈 Click en "ANÁLISIS COMPLETO"
4. 📋 Ver resultados en las pestañas:
   - Resumen: Análisis ejecutivo
   - Resultados: Tabla detallada
   - Gráficos: Visualización interactiva
   - Logs: Registro de operaciones
5. 💾 Exportar resultados a PDF/CSV/JSON
```

### 3. Versión Consola
```
Menú principal:
1. 📈 Analizar criptomonedas disponibles
2. 🔍 Analizar criptomoneda específica
3. 📁 Listar criptomonedas disponibles
4. 💾 Exportar resultados anteriores
5. 📊 Mostrar gráficos
6. 🚪 Salir
```

## 📁 Estructura del Proyecto

```
crypto_analyzer/
│
├── main_gui.py          # Interfaz gráfica principal (1400+ líneas)
├── functions.py         # Funciones de análisis (1500+ líneas)
├── main.py             # Versión consola del sistema
├── requirements.txt     # Dependencias de Python
├── README.md           # Este archivo
├── .gitignore          # Archivos ignorados por git
│
├── data/               # Carpeta para archivos CSV
│   ├── Bitcoin.csv     # Ejemplo de datos
│   ├── Ethereum.csv    # Ejemplo de datos
│   └── ...
│
├── resultados/         # Exportaciones automáticas
│   ├── analisis_20240101_1200.pdf
│   ├── analisis_20240101_1200.csv
│   └── ...
│
└── __pycache__/        # Caché de Python (no subir)
```

## 🛠️ Tecnologías Utilizadas

- **Python 3.8+**: Lenguaje principal
- **Tkinter**: Interfaz gráfica de usuario
- **Pandas**: Manipulación y análisis de datos
- **NumPy**: Cálculos numéricos
- **Matplotlib**: Visualización de datos
- **Scikit-learn**: Algoritmos de predicción
- **ReportLab**: Generación de PDFs (opcional)

## 📊 Algoritmos Implementados

### 1. Extracción de Tendencias
- Regresión lineal para tendencias corto/medio plazo
- Medias móviles (7, 14, 30 días)
- RSI simplificado (Relative Strength Index)
- Análisis de volatilidad

### 2. Predicción de Precios
- Modelo de regresión lineal
- Medias móviles exponenciales
- Análisis de tendencia histórica
- Combinación ponderada de métodos

### 3. Sistema de Decisión
- Puntuación multifactorial
- 5 factores ponderados:
  - Tendencia (30%)
  - Precio vs Media (25%)
  - Predicción (25%)
  - Volatilidad (10%)
  - Posición en rango (10%)
- 3 niveles de decisión:
  - COMPRAR / COMPRAR FUERTE
  - VENDER / VENDER FUERTE
  - MANTENER

## 💡 Ejemplos de Uso

### Análisis de Bitcoin
```python
# Cargar datos
df = importar_base_cripto("Bitcoin", "data")

# Extraer tendencia
precio, tendencia = extraer_tendencias_offline(df)
print(f"Bitcoin: ${precio:,.2f} - Tendencia: {tendencia}")

# Predecir precio
prediccion = predecir_precio(df)
print(f"Predicción 24h: ${prediccion['prediccion_final']:,.2f}")
```

### Exportar Análisis Completo
```python
# Analizar múltiples criptomonedas
resultados = analisis_lote_criptos(["Bitcoin", "Ethereum", "BNB"], "data")

# Exportar a PDF con todos los gráficos
exportar_a_pdf(resultados, "analisis_completo.pdf")
```

## 🔧 Solución de Problemas

### Problema: Error al importar CSV
**Solución:**
1. Verificar formato de fecha: `dd.mm.yyyy`
2. Asegurar columnas requeridas: `Date, Close`
3. Usar coma como separador decimal: `3.106,41`

### Problema: Tkinter no funciona
**Solución:**
```bash
# Ubuntu/Debian
sudo apt-get install python3-tk

# macOS
brew install python-tk

# Windows (generalmente viene instalado)
```

### Problema: No se genera PDF
**Solución:**
```bash
# Instalar ReportLab
pip install reportlab

# O usar formatos alternativos
exportar_resultados(resultados, 'csv')  # CSV
exportar_resultados(resultados, 'json') # JSON
```

## 📈 Ejemplo de Salida

### Resumen en Consola
```
RESUMEN DE ANÁLISIS DE CRIPTOMONEDAS
========================================================================
CRIPTO          PRECIO    TENDENCIA       MEDIA   PREDICCIÓN  CAMBIO %      DECISIÓN      CONFIANZA
------------------------------------------------------------------------
Bitcoin      $45,231.50       ALTA    $42,100.25   $46,500.00     +3.5%   COMPRAR FUERTE        85%
Ethereum      $3,125.40       ALTA     $2,980.75    $3,200.00     +4.2%        COMPRAR          75%
BNB             $890.25     ESTABLE      $875.50      $895.00     +0.5%        MANTENER          60%
```

### Gráficos Generados
1. **Precio histórico** con medias móviles
2. **Gráfico de velas** (últimos 20 días)
3. **Volumen de transacciones**
4. **Distribución de precios**
5. **Análisis de tendencia**
6. **Factores de decisión**

## 🤝 Contribuciones

Las contribuciones son bienvenidas. Por favor:

1. Fork el repositorio
2. Crea una rama para tu feature (`git checkout -b feature/AmazingFeature`)
3. Commit tus cambios (`git commit -m 'Add some AmazingFeature'`)
4. Push a la rama (`git push origin feature/AmazingFeature`)
5. Abre un Pull Request

## 📝 Licencia

Distribuido bajo la licencia MIT. Ver `LICENSE` para más información.

## ⚠️ Descargo de Responsabilidad

**ADVERTENCIA:** Este software es para fines educativos y de investigación. No constituye asesoramiento financiero. Las criptomonedas son activos de alta volatilidad. Invierta bajo su propio riesgo.

## 🙏 Agradecimientos

- A la comunidad de Python por las excelentes librerías
- A los contribuidores de pandas, matplotlib y scikit-learn
- A todos los que prueben y reporten issues

---
⭐ **Dale una estrella si te gusta este proyecto!** ⭐
```

## 9. Resumen de Comandos para Usuario Final

```bash
# 1. Clonar repositorio
git clone https://github.com/tu-usuario/crypto-analyzer.git
cd crypto-analyzer

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Ejecutar aplicación (opción GUI - recomendada)
python main_gui.py

# 4. Ejecutar versión consola (alternativa)
python main.py

# 5. Preparar datos: colocar archivos CSV en carpeta data/
# Formato: NombreCripto.csv (ej: Bitcoin.csv)
```

## 10. Notas Importantes

1. **Primera ejecución**: Creará automáticamente las carpetas `data/` y `resultados/`
2. **Formato CSV**: Usar formato europeo (dd.mm.yyyy, coma como decimal)
3. **Requisitos mínimos**: 4GB RAM, 1GB espacio en disco
4. **Sistema operativo**: Windows 10+, macOS 10.15+, Ubuntu 18.04+
5. **Python**: Versión 3.8 o superior