import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime, timedelta
import os
import re
from sklearn.linear_model import LinearRegression
import warnings
warnings.filterwarnings('ignore')

# ==============================
# FUNCIONES DE CARGA DE DATOS
# ==============================

def importar_base_cripto(nombre_cripto: str, carpeta_data: str = "data") -> pd.DataFrame:
    """
    Importa datos de criptomoneda desde archivo CSV con formato europeo
    """
    archivo_csv = os.path.join(carpeta_data, f"{nombre_cripto}.csv")
    
    if not os.path.exists(archivo_csv):
        print(f"Archivo no encontrado: {archivo_csv}")
        return crear_datos_ejemplo_cripto(nombre_cripto)
    
    try:
        # Leer CSV - manejar diferentes codificaciones
        encodings = ['utf-8-sig', 'latin-1', 'iso-8859-1', 'cp1252']
        df = None
        
        for encoding in encodings:
            try:
                df = pd.read_csv(archivo_csv, encoding=encoding, sep=',')
                break
            except UnicodeDecodeError:
                continue
        
        if df is None:
            raise ValueError("No se pudo leer el archivo con ninguna codificación")
        
        # Limpiar nombres de columnas (eliminar BOM si existe)
        df.columns = df.columns.str.replace('﻿', '').str.strip()
        
        # Renombrar columnas basado en los nombres observados
        column_mapping = {}
        
        # Buscar columnas por patrones
        for col in df.columns:
            col_lower = col.lower()
            if 'fecha' in col_lower or 'date' in col_lower:
                column_mapping[col] = 'Date'
            elif 'último' in col_lower or 'last' in col_lower or 'close' in col_lower:
                column_mapping[col] = 'Close'
            elif 'apertura' in col_lower or 'open' in col_lower:
                column_mapping[col] = 'Open'
            elif 'máximo' in col_lower or 'max' in col_lower or 'high' in col_lower:
                column_mapping[col] = 'High'
            elif 'mínimo' in col_lower or 'min' in col_lower or 'low' in col_lower:
                column_mapping[col] = 'Low'
            elif 'vol' in col_lower:
                column_mapping[col] = 'Volume'
            elif '%' in col or 'var' in col_lower:
                column_mapping[col] = 'Change'
        
        df.rename(columns=column_mapping, inplace=True)
        
        # Verificar que tenemos las columnas necesarias
        required_cols = ['Date', 'Close']
        for col in required_cols:
            if col not in df.columns:
                # Intentar nombres alternativos
                if col == 'Close':
                    for alt in ['Last', 'Último', 'Price']:
                        if alt in df.columns:
                            df.rename(columns={alt: 'Close'}, inplace=True)
                            break
        
        if 'Close' not in df.columns:
            raise ValueError(f"Columna requerida 'Close' no encontrada en {nombre_cripto}")
        
        if 'Date' not in df.columns:
            # Buscar columna de fecha con nombres alternativos
            for date_col in ['Fecha', 'TIME', 'timestamp']:
                if date_col in df.columns:
                    df.rename(columns={date_col: 'Date'}, inplace=True)
                    break
        
        if 'Date' not in df.columns:
            raise ValueError(f"Columna requerida 'Date' no encontrada en {nombre_cripto}")
        
        # Convertir fecha (formato dd.mm.yyyy)
        try:
            df['Date'] = pd.to_datetime(df['Date'], format='%d.%m.%Y')
        except:
            # Intentar otros formatos comunes
            try:
                df['Date'] = pd.to_datetime(df['Date'], format='%Y-%m-%d')
            except:
                try:
                    df['Date'] = pd.to_datetime(df['Date'], format='%m/%d/%Y')
                except:
                    # Último intento
                    df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
        
        # Eliminar filas con fecha inválida
        df = df.dropna(subset=['Date'])
        
        df.set_index('Date', inplace=True)
        
        # Convertir columnas numéricas (manejar formato europeo)
        numeric_cols = ['Open', 'High', 'Low', 'Close', 'Volume', 'Change']
        
        for col in numeric_cols:
            if col in df.columns:
                if col == 'Volume':
                    # Convertir volumen (ej: "7,09M" -> 7090000)
                    df[col] = df[col].astype(str).apply(convertir_volumen)
                elif col == 'Change':
                    # Convertir cambio porcentual (ej: "-1,97%" -> -1.97)
                    if df[col].dtype == object:
                        df[col] = df[col].astype(str).str.replace('%', '').str.replace(',', '.')
                    df[col] = pd.to_numeric(df[col], errors='coerce')
                else:
                    # Convertir precios (formato europeo: "3.106,41" -> 3106.41)
                    if df[col].dtype == object:
                        df[col] = df[col].astype(str).apply(convertir_precio_europeo)
                    df[col] = pd.to_numeric(df[col], errors='coerce')
        
        # Asegurar que existan todas las columnas OHLCV
        if 'Open' not in df.columns and 'Close' in df.columns:
            df['Open'] = df['Close']
        if 'High' not in df.columns:
            df['High'] = df[['Open', 'Close']].max(axis=1) if 'Open' in df.columns else df['Close']
        if 'Low' not in df.columns:
            df['Low'] = df[['Open', 'Close']].min(axis=1) if 'Open' in df.columns else df['Close']
        if 'Volume' not in df.columns:
            df['Volume'] = np.nan
        
        # Completar valores NaN en columnas críticas
        if 'Close' in df.columns:
            df['Close'] = df['Close'].fillna(method='ffill').fillna(method='bfill')
            if 'Open' in df.columns:
                df['Open'] = df['Open'].fillna(df['Close'])
            if 'High' in df.columns:
                df['High'] = df['High'].fillna(df[['Open', 'Close']].max(axis=1))
            if 'Low' in df.columns:
                df['Low'] = df['Low'].fillna(df[['Open', 'Close']].min(axis=1))
        
        # Ordenar por fecha (más antiguo primero) solo si hay datos
        if not df.empty:
            df.sort_index(ascending=True, inplace=True)
        
        # Validar que tenemos datos suficientes
        if df.empty:
            print(f"⚠️ DataFrame vacío después de procesar {nombre_cripto}")
            return crear_datos_ejemplo_cripto(nombre_cripto)
        
        if df['Close'].isnull().all():
            print(f"⚠️ Todos los valores de 'Close' son nulos en {nombre_cripto}")
            return crear_datos_ejemplo_cripto(nombre_cripto)
        
        print(f"✅ Datos cargados correctamente: {nombre_cripto} ({len(df)} registros)")
        return df
        
    except Exception as e:
        print(f"❌ Error cargando {nombre_cripto}: {str(e)}")
        import traceback
        traceback.print_exc()
        return crear_datos_ejemplo_cripto(nombre_cripto)

def listar_criptomonedas_disponibles(carpeta_data: str = "data") -> list:
    """
    Lista todas las criptomonedas disponibles en la carpeta de datos
    Retorna una lista de nombres de criptomonedas (sin extensión .csv)
    """
    criptos_disponibles = []
    
    try:
        # Verificar si la carpeta existe
        if not os.path.exists(carpeta_data):
            print(f"Carpeta '{carpeta_data}' no encontrada. Creandola...")
            try:
                os.makedirs(carpeta_data, exist_ok=True)
                print(f"Carpeta '{carpeta_data}' creada exitosamente")
            except Exception as e:
                print(f"Error creando carpeta: {str(e)}")
            
            # Devolver lista por defecto
            default_criptos = ["Bitcoin", "Ethereum", "BNB", "XRP", "Tether", "Solana", "Cardano", "Dogecoin"]
            print(f"Usando lista por defecto: {len(default_criptos)} criptomonedas")
            return default_criptos
        
        # Obtener todos los archivos en la carpeta
        try:
            archivos = os.listdir(carpeta_data)
        except PermissionError:
            print(f"Permiso denegado para acceder a '{carpeta_data}'")
            return ["Bitcoin", "Ethereum"]
        except Exception as e:
            print(f"Error accediendo a '{carpeta_data}': {str(e)}")
            return ["Bitcoin", "Ethereum"]
        
        # Filtrar archivos CSV
        archivos_csv = []
        for archivo in archivos:
            # Ignorar archivos ocultos y directorios
            if archivo.startswith('.'):
                continue
            
            # Verificar si es archivo CSV
            if archivo.lower().endswith('.csv'):
                ruta_completa = os.path.join(carpeta_data, archivo)
                if os.path.isfile(ruta_completa):
                    archivos_csv.append(archivo)
        
        # Extraer nombres de criptomonedas (sin extensión .csv)
        for archivo_csv in archivos_csv:
            nombre_cripto = archivo_csv.replace('.csv', '').replace('.CSV', '')
            
            # Validar que no esté vacío
            if nombre_cripto.strip():
                criptos_disponibles.append(nombre_cripto)
        
        # Si no hay archivos CSV, crear algunos ejemplos
        if not criptos_disponibles:
            print(f"No se encontraron archivos CSV en '{carpeta_data}'")
            
            # Usar lista por defecto
            default_criptos = ["Bitcoin", "Ethereum", "BNB", "XRP", "Tether"]
            criptos_disponibles = default_criptos
            print(f"Usando lista por defecto: {len(default_criptos)} criptomonedas")
        
        # Ordenar alfabéticamente
        criptos_disponibles.sort()
        
        print(f"{len(criptos_disponibles)} criptomonedas encontradas en '{carpeta_data}':")
        for i, cripto in enumerate(criptos_disponibles, 1):
            print(f"   {i:2d}. {cripto}")
        
        return criptos_disponibles
        
    except Exception as e:
        print(f"ERROR listando criptomonedas: {str(e)}")
        import traceback
        traceback.print_exc()
        
        # Devolver lista por defecto en caso de error crítico
        return ["Bitcoin", "Ethereum", "BNB"]

def convertir_precio_europeo(valor: str) -> float:
    """
    Convierte precio en formato europeo a float
    Ejemplo: "3.106,41" -> 3106.41
    """
    if pd.isna(valor):
        return np.nan
    
    valor_str = str(valor).strip()
    
    # Remover símbolos de moneda
    valor_str = valor_str.replace('$', '').replace('€', '').replace('£', '').replace('¥', '').strip()
    
    # Si ya es un número válido, retornarlo
    try:
        return float(valor_str)
    except ValueError:
        pass
    
    # Manejar formato europeo con punto como separador de miles y coma decimal
    if '.' in valor_str and ',' in valor_str:
        # Si hay punto antes de coma, es formato europeo
        if valor_str.find('.') < valor_str.find(','):
            valor_str = valor_str.replace('.', '').replace(',', '.')
        # Si no, asumir que la coma es separador de miles
        else:
            valor_str = valor_str.replace(',', '')
    elif ',' in valor_str:
        # Solo coma, asumir que es separador decimal
        valor_str = valor_str.replace(',', '.')
    
    # Intentar convertir
    try:
        return float(valor_str)
    except ValueError:
        # Último intento: eliminar todos los caracteres no numéricos excepto punto y signo negativo
        valor_str = re.sub(r'[^\d\.\-]', '', valor_str)
        try:
            return float(valor_str) if valor_str else np.nan
        except:
            return np.nan

def convertir_volumen(valor: str) -> float:
    """
    Convierte volumen con sufijos (K, M, B) a número
    Ejemplo: "7,09M" -> 7090000, "388,86K" -> 388860
    """
    if pd.isna(valor):
        return np.nan
    
    valor_str = str(valor).strip().upper()
    
    # Remover caracteres no deseados
    valor_str = valor_str.replace('$', '').replace('€', '').replace(' ', '')
    
    # Manejar comas y puntos
    if ',' in valor_str and '.' in valor_str:
        # Asumir que la coma es decimal y el punto es miles
        if valor_str.find(',') < valor_str.find('.'):
            valor_str = valor_str.replace('.', '').replace(',', '.')
        else:
            valor_str = valor_str.replace(',', '')
    elif ',' in valor_str:
        # Coma como separador decimal
        valor_str = valor_str.replace(',', '.')
    
    # Multiplicadores
    multipliers = {
        'K': 1000,
        'M': 1000000,
        'B': 1000000000,
        'T': 1000000000000
    }
    
    # Buscar sufijo
    for suffix, multiplier in multipliers.items():
        if suffix in valor_str:
            num_str = valor_str.replace(suffix, '').strip()
            try:
                return float(num_str) * multiplier
            except:
                # Intentar limpiar más
                num_str = re.sub(r'[^\d\.\-]', '', num_str)
                try:
                    return float(num_str) * multiplier if num_str else np.nan
                except:
                    return np.nan
    
    # Sin sufijo
    try:
        return float(valor_str)
    except:
        # Último intento
        valor_str = re.sub(r'[^\d\.\-]', '', valor_str)
        try:
            return float(valor_str) if valor_str else np.nan
        except:
            return np.nan

def crear_datos_ejemplo_cripto(nombre_cripto: str) -> pd.DataFrame:
    """
    Crea datos de ejemplo basados en valores realistas
    """
    print(f"Creando datos de ejemplo para {nombre_cripto}...")
    
    # Valores base realistas según la criptomoneda
    base_prices = {
        'Bitcoin': 45000,
        'Ethereum': 3100,
        'BNB': 890,
        'XRP': 0.62,
        'Tether': 1.0,
        'Solana': 180,
        'Cardano': 0.6,
        'Dogecoin': 0.15
    }
    
    volatilities = {
        'Bitcoin': 0.03,  # 3% de volatilidad diaria
        'Ethereum': 0.04,
        'BNB': 0.05,
        'XRP': 0.06,
        'Tether': 0.001,
        'Solana': 0.07,
        'Cardano': 0.05,
        'Dogecoin': 0.08
    }
    
    base_price = base_prices.get(nombre_cripto, 100)
    volatility = volatilities.get(nombre_cripto, 0.03)
    
    # Crear rango de fechas (últimos 90 días)
    end_date = datetime.now()
    start_date = end_date - timedelta(days=90)
    dates = pd.date_range(start=start_date, end=end_date, freq='D')
    
    np.random.seed(42)
    n_days = len(dates)
    
    # Generar precios con caminata aleatoria
    prices = []
    current_price = base_price
    
    for i in range(n_days):
        # Cambio porcentual aleatorio
        change = np.random.normal(0, volatility)
        
        # Tendencia semanal
        weekly_trend = np.sin(i / 7 * 2 * np.pi) * 0.01 * base_price
        
        current_price = current_price * (1 + change) + weekly_trend
        current_price = max(current_price, base_price * 0.5)  # Precio mínimo
        
        prices.append(current_price)
    
    # Crear DataFrame con formato similar al CSV
    df = pd.DataFrame({
        'Open': [p * (1 + np.random.uniform(-0.01, 0.01)) for p in prices],
        'High': [p * (1 + np.random.uniform(0.01, 0.03)) for p in prices],
        'Low': [p * (1 - np.random.uniform(0.01, 0.03)) for p in prices],
        'Close': prices,
        'Volume': [np.random.uniform(1e6, 1e7) for _ in prices],
        'Change': [(prices[i] - prices[i-1]) / prices[i-1] * 100 if i > 0 else 0 for i in range(n_days)]
    }, index=dates)
    
    # Formatear como los CSV originales
    df['Change'] = df['Change'].apply(lambda x: f"{x:+.2f}%")
    
    return df

def validar_dataframe(df: pd.DataFrame, nombre_cripto: str = "") -> bool:
    """
    Valida que el dataframe tenga la estructura y datos mínimos
    """
    if df.empty:
        print(f"⚠️ DataFrame vacío para {nombre_cripto}")
        return False
    
    if 'Close' not in df.columns:
        print(f"⚠️ Columna 'Close' no encontrada en {nombre_cripto}")
        return False
    
    if df['Close'].isnull().all():
        print(f"⚠️ Todos los valores de 'Close' son nulos en {nombre_cripto}")
        return False
    
    if len(df) < 5:
        print(f"⚠️ Pocos datos disponibles para {nombre_cripto}: {len(df)} registros")
        return False
    
    return True

# ==============================
# FUNCIONES DE ANÁLISIS
# ==============================

def extraer_tendencias_offline(df_crypto: pd.DataFrame) -> tuple:
    """
    Calcula tendencia basada en datos históricos
    """
    if len(df_crypto) < 5:
        current_price = df_crypto['Close'].iloc[-1] if len(df_crypto) > 0 else 0
        return current_price, 'ESTABLE'
    
    current_price = df_crypto['Close'].iloc[-1]
    
    # Calcular múltiples indicadores de tendencia
    last_5 = df_crypto['Close'].tail(5).values
    last_10 = df_crypto['Close'].tail(10).values if len(df_crypto) >= 10 else last_5
    
    # Tendencia corto plazo (5 días)
    x_short = np.arange(len(last_5))
    try:
        slope_short, _ = np.polyfit(x_short, last_5, 1)
    except:
        slope_short = 0
    
    # Tendencia medio plazo
    x_medium = np.arange(len(last_10))
    try:
        slope_medium, _ = np.polyfit(x_medium, last_10, 1)
    except:
        slope_medium = 0
    
    # Promedios móviles
    ma_5 = last_5.mean()
    ma_10 = last_10.mean()
    
    # RSI simplificado (últimos 14 días)
    if len(df_crypto) >= 14:
        last_14 = df_crypto['Close'].tail(14).values
        gains = np.sum(np.where(np.diff(last_14) > 0, np.diff(last_14), 0))
        losses = np.abs(np.sum(np.where(np.diff(last_14) < 0, np.diff(last_14), 0)))
        
        if losses == 0:
            rsi = 100
        else:
            rs = gains / losses
            rsi = 100 - (100 / (1 + rs))
    else:
        rsi = 50
    
    # Determinar tendencia basada en múltiples factores
    weight_slope = 0.4
    weight_ma = 0.3
    weight_rsi = 0.3
    
    # Factor de pendiente (normalizado)
    slope_factor = (slope_short + slope_medium) / 2 / current_price if current_price > 0 else 0
    
    # Factor de promedio móvil
    ma_factor = 1 if ma_5 > ma_10 else -1 if ma_5 < ma_10 else 0
    
    # Factor RSI
    rsi_factor = 1 if rsi > 55 else -1 if rsi < 45 else 0
    
    # Puntaje combinado
    score = (slope_factor * 100 * weight_slope + 
             ma_factor * weight_ma + 
             rsi_factor * weight_rsi)
    
    # Clasificar tendencia
    if score > 0.1:
        tendencia = 'ALTA'
    elif score < -0.1:
        tendencia = 'BAJA'
    else:
        tendencia = 'ESTABLE'
    
    return current_price, tendencia

def calcular_indicadores(df_crypto: pd.DataFrame) -> dict:
    """
    Calcula indicadores técnicos adicionales
    """
    if len(df_crypto) < 10:
        return {}
    
    prices = df_crypto['Close']
    
    # Medias móviles
    ma_7 = prices.tail(7).mean()
    ma_14 = prices.tail(14).mean() if len(df_crypto) >= 14 else ma_7
    ma_30 = prices.tail(30).mean() if len(df_crypto) >= 30 else ma_14
    
    # Volatilidad (desviación estándar de los retornos)
    returns = prices.pct_change().dropna()
    if len(returns) > 0:
        volatilidad = returns.std() * np.sqrt(365)  # Volatilidad anualizada
    else:
        volatilidad = 0
    
    # Máximos y mínimos recientes
    max_30 = prices.tail(30).max() if len(df_crypto) >= 30 else prices.max()
    min_30 = prices.tail(30).min() if len(df_crypto) >= 30 else prices.min()
    
    # Distancia a máximos/minimos
    current_price = prices.iloc[-1]
    if max_30 > 0:
        distancia_max = ((current_price - max_30) / max_30) * 100
    else:
        distancia_max = 0
    
    if min_30 > 0:
        distancia_min = ((current_price - min_30) / min_30) * 100
    else:
        distancia_min = 0
    
    return {
        'MA_7': ma_7,
        'MA_14': ma_14,
        'MA_30': ma_30,
        'volatilidad': volatilidad,
        'max_30': max_30,
        'min_30': min_30,
        'distancia_max': distancia_max,
        'distancia_min': distancia_min
    }

def limpieza_datos(df_crypto: pd.DataFrame) -> dict:
    """
    Limpia datos y calcula múltiples estadísticas
    """
    dataframe = df_crypto.copy()
    
    # Eliminar duplicados
    dataframe = dataframe[~dataframe.index.duplicated(keep='first')]
    
    # Eliminar valores nulos en Close
    initial_count = len(dataframe)
    dataframe.dropna(subset=['Close'], inplace=True)
    
    if len(dataframe) == 0:
        return {
            'media': 0,
            'media_ponderada': 0,
            'mediana': 0,
            'desviacion': 0,
            'rango': 0,
            'count_original': initial_count,
            'count_limpio': 0,
            'precio_min': 0,
            'precio_max': 0
        }
    
    # Eliminar outliers usando método IQR (solo si hay suficientes datos)
    if len(dataframe) >= 10:
        Q1 = dataframe['Close'].quantile(0.25)
        Q3 = dataframe['Close'].quantile(0.75)
        IQR = Q3 - Q1
        
        if IQR > 0:  # Solo filtrar si hay variación
            lower_bound = Q1 - 1.5 * IQR
            upper_bound = Q3 + 1.5 * IQR
            dataframe = dataframe[(dataframe['Close'] >= lower_bound) & 
                                 (dataframe['Close'] <= upper_bound)]
    
    # Calcular estadísticas
    media = dataframe['Close'].mean()
    
    # Media ponderada por volumen (si existe)
    if 'Volume' in dataframe.columns and dataframe['Volume'].sum() > 0:
        try:
            media_ponderada = np.average(dataframe['Close'], weights=dataframe['Volume'])
        except:
            media_ponderada = media
    else:
        media_ponderada = media
    
    mediana = dataframe['Close'].median()
    desviacion = dataframe['Close'].std()
    rango = dataframe['Close'].max() - dataframe['Close'].min()
    precio_min = dataframe['Close'].min()
    precio_max = dataframe['Close'].max()
    
    return {
        'media': media,
        'media_ponderada': media_ponderada,
        'mediana': mediana,
        'desviacion': desviacion,
        'rango': rango,
        'count_original': initial_count,
        'count_limpio': len(dataframe),
        'precio_min': precio_min,
        'precio_max': precio_max
    }

def predecir_precio(df_crypto: pd.DataFrame, dias_futuro: int = 1) -> dict:
    """
    Predice el precio futuro usando múltiples métodos
    """
    if len(df_crypto) < 10:
        if len(df_crypto) > 0:
            current_price = df_crypto['Close'].iloc[-1]
        else:
            current_price = 0
        return {
            'precio_actual': current_price,
            'prediccion_linear': current_price,
            'prediccion_media_movil': current_price,
            'prediccion_tendencia': current_price,
            'prediccion_final': current_price,
            'intervalo_confianza': (current_price * 0.95, current_price * 1.05),
            'probabilidad_alcista': 0.5,
            'cambio_porcentual': 0
        }
    
    prices = df_crypto['Close'].values
    current_price = prices[-1]
    
    # Método 1: Regresión lineal
    try:
        X = np.arange(len(prices)).reshape(-1, 1)
        y = prices.reshape(-1, 1)
        
        model_linear = LinearRegression()
        model_linear.fit(X, y)
        
        prediccion_linear = model_linear.predict([[len(prices) + dias_futuro - 1]])[0][0]
        
        # Limitar cambio máximo (20% por día)
        max_change = 0.2
        prediccion_linear = max(
            current_price * (1 - max_change),
            min(prediccion_linear, current_price * (1 + max_change))
        )
    except:
        prediccion_linear = current_price
    
    # Método 2: Media móvil exponencial
    try:
        # EMA de 7 días
        alpha = 2 / (7 + 1)
        ema = prices[0]
        for price in prices[1:]:
            ema = alpha * price + (1 - alpha) * ema
        
        prediccion_ema = ema
    except:
        prediccion_ema = current_price
    
    # Método 3: Tendencia basada en últimos n días
    try:
        last_n = min(10, len(prices))
        recent_prices = prices[-last_n:]
        if len(recent_prices) > 1:
            daily_returns = np.diff(recent_prices) / recent_prices[:-1]
            avg_return = np.mean(daily_returns) if len(daily_returns) > 0 else 0
            prediccion_tendencia = current_price * (1 + avg_return) ** dias_futuro
        else:
            prediccion_tendencia = current_price
    except:
        prediccion_tendencia = current_price
    
    # Combinar predicciones (promedio ponderado)
    peso_linear = 0.4
    peso_ema = 0.3
    peso_tendencia = 0.3
    
    prediccion_final = (
        prediccion_linear * peso_linear +
        prediccion_ema * peso_ema +
        prediccion_tendencia * peso_tendencia
    )
    
    # Calcular intervalo de confianza (80% de confianza)
    if len(prices) >= 20:
        recent_prices = prices[-20:]
        if len(recent_prices) > 1:
            returns = np.diff(recent_prices) / recent_prices[:-1]
            std_return = np.std(returns) if len(returns) > 0 else 0.05
            intervalo_superior = prediccion_final * (1 + 1.28 * std_return)
            intervalo_inferior = prediccion_final * (1 - 1.28 * std_return)
        else:
            intervalo_superior = prediccion_final * 1.1
            intervalo_inferior = prediccion_final * 0.9
    else:
        intervalo_superior = prediccion_final * 1.1
        intervalo_inferior = prediccion_final * 0.9
    
    # Calcular probabilidad alcista basada en tendencia
    if len(prices) >= 5:
        recent_trend = (prices[-1] - prices[-5]) / prices[-5] if prices[-5] > 0 else 0
        probabilidad_alcista = 0.5 + min(0.4, max(-0.4, recent_trend * 10))
        probabilidad_alcista = max(0, min(1, probabilidad_alcista))  # Asegurar entre 0 y 1
    else:
        probabilidad_alcista = 0.5
    
    # Calcular cambio porcentual
    if current_price > 0:
        cambio_porcentual = ((prediccion_final - current_price) / current_price * 100)
    else:
        cambio_porcentual = 0
    
    return {
        'precio_actual': current_price,
        'prediccion_linear': prediccion_linear,
        'prediccion_media_movil': prediccion_ema,
        'prediccion_tendencia': prediccion_tendencia,
        'prediccion_final': prediccion_final,
        'intervalo_confianza': (intervalo_inferior, intervalo_superior),
        'probabilidad_alcista': probabilidad_alcista,
        'cambio_porcentual': cambio_porcentual
    }

def tomar_desiciones(current_price: float, estadisticas: dict, 
                    prediccion: dict, tendencia: str) -> dict:
    """
    Toma decisión de compra/venta basada en múltiples factores
    """
    # Factores de decisión
    factores = {
        'tendencia': 0,
        'precio_vs_media': 0,
        'prediccion': 0,
        'volatilidad': 0,
        'posicion_rango': 0
    }
    
    # 1. Factor tendencia
    if tendencia == 'ALTA':
        factores['tendencia'] = 1
    elif tendencia == 'BAJA':
        factores['tendencia'] = -1
    
    # 2. Factor precio vs media
    media_ponderada = estadisticas.get('media_ponderada', current_price)
    if media_ponderada > 0:
        desviacion_media = (current_price - media_ponderada) / media_ponderada
        
        if desviacion_media < -0.05:  # 5% debajo de la media
            factores['precio_vs_media'] = 1  # Buen precio para comprar
        elif desviacion_media > 0.05:  # 5% sobre la media
            factores['precio_vs_media'] = -1  # Buen precio para vender
    
    # 3. Factor predicción
    cambio_predicho = prediccion.get('cambio_porcentual', 0)
    if cambio_predicho > 2:  # Predice suba > 2%
        factores['prediccion'] = 1
    elif cambio_predicho < -2:  # Predice baja > 2%
        factores['prediccion'] = -1
    
    # 4. Factor volatilidad
    media_val = estadisticas.get('media', current_price)
    desviacion_val = estadisticas.get('desviacion', 0)
    if media_val > 0:
        volatilidad = desviacion_val / media_val
        if volatilidad < 0.02:  # Baja volatilidad
            factores['volatilidad'] = 0.5  # Más seguro
        elif volatilidad > 0.05:  # Alta volatilidad
            factores['volatilidad'] = -0.5  # Más riesgoso
    
    # 5. Factor posición en rango
    precio_min = estadisticas.get('precio_min', current_price)
    precio_max = estadisticas.get('precio_max', current_price)
    
    if precio_max > precio_min:
        posicion_relativa = (current_price - precio_min) / (precio_max - precio_min)
        if posicion_relativa < 0.3:  # En el 30% inferior del rango
            factores['posicion_rango'] = 1
        elif posicion_relativa > 0.7:  # En el 30% superior del rango
            factores['posicion_rango'] = -1
    
    # Calcular puntaje total
    pesos = {
        'tendencia': 0.3,
        'precio_vs_media': 0.25,
        'prediccion': 0.25,
        'volatilidad': 0.1,
        'posicion_rango': 0.1
    }
    
    puntaje_total = sum(factores[key] * pesos[key] for key in factores)
    
    # Determinar decisión basada en puntaje
    if puntaje_total > 0.3:
        decision = 'COMPRAR FUERTE'
        confianza = min(0.9, (puntaje_total + 1) / 2)
    elif puntaje_total > 0.1:
        decision = 'COMPRAR'
        confianza = (puntaje_total + 0.5) / 1.5
    elif puntaje_total < -0.3:
        decision = 'VENDER FUERTE'
        confianza = min(0.9, (-puntaje_total + 1) / 2)
    elif puntaje_total < -0.1:
        decision = 'VENDER'
        confianza = (-puntaje_total + 0.5) / 1.5
    else:
        decision = 'MANTENER'
        confianza = 0.5
    
    # Asegurar que confianza esté entre 0 y 1
    confianza = max(0, min(1, confianza))
    
    # Razones para la decisión
    razones = []
    if factores['tendencia'] > 0:
        razones.append("Tendencia alcista")
    elif factores['tendencia'] < 0:
        razones.append("Tendencia bajista")
    
    if factores['precio_vs_media'] > 0:
        razones.append("Precio bajo respecto a la media")
    elif factores['precio_vs_media'] < 0:
        razones.append("Precio alto respecto a la media")
    
    if factores['prediccion'] > 0:
        razones.append("Predicción positiva")
    elif factores['prediccion'] < 0:
        razones.append("Predicción negativa")
    
    if not razones:
        razones.append("Señales mixtas")
    
    return {
        'decision': decision,
        'confianza': confianza,
        'puntaje': puntaje_total,
        'factores': factores,
        'razones': razones
    }

# ==============================
# FUNCIONES DE VISUALIZACIÓN
# ==============================

def visualizacion_completa(df_crypto: pd.DataFrame, nombre_cripto: str,
                          estadisticas: dict, prediccion: dict,
                          decision_info: dict, tendencia: str):
    """
    Crea visualización completa para una criptomoneda
    """
    fig = plt.figure(figsize=(18, 12))
    fig.suptitle(f'ANÁLISIS COMPLETO - {nombre_cripto}', fontsize=16, fontweight='bold')
    
    current_price = df_crypto['Close'].iloc[-1] if len(df_crypto) > 0 else 0
    
    # Gráfico 1: Precio histórico con medias móviles
    ax1 = plt.subplot(3, 3, 1)
    if len(df_crypto) > 0:
        ax1.plot(df_crypto.index, df_crypto['Close'], label='Precio', linewidth=2, color='blue', alpha=0.7)
        
        # Calcular y plotear medias móviles
        for periodo, color in [(7, 'orange'), (14, 'green'), (30, 'red')]:
            if len(df_crypto) >= periodo:
                ma = df_crypto['Close'].rolling(window=periodo).mean()
                ax1.plot(df_crypto.index, ma, label=f'MA{periodo}', linestyle='--', color=color, alpha=0.7)
    
    ax1.set_title('Precio Histórico y Medias Móviles', fontweight='bold')
    ax1.set_xlabel('Fecha')
    ax1.set_ylabel('Precio ($)')
    if len(df_crypto) > 0:
        ax1.legend()
    ax1.grid(True, alpha=0.3)
    ax1.tick_params(axis='x', rotation=45)
    
    # Gráfico 2: Volumen
    ax2 = plt.subplot(3, 3, 2)
    if 'Volume' in df_crypto.columns and len(df_crypto) > 0:
        ax2.bar(df_crypto.index, df_crypto['Volume'], alpha=0.7, color='purple')
    ax2.set_title('Volumen de Transacciones', fontweight='bold')
    ax2.set_xlabel('Fecha')
    ax2.set_ylabel('Volumen')
    ax2.grid(True, alpha=0.3, axis='y')
    ax2.tick_params(axis='x', rotation=45)
    
    # Gráfico 3: Análisis de decisión
    ax3 = plt.subplot(3, 3, 3)
    factores = decision_info.get('factores', {})
    nombres = list(factores.keys())
    valores = list(factores.values())
    colores = ['green' if v > 0 else 'red' if v < 0 else 'gray' for v in valores]
    
    if nombres:
        bars = ax3.bar(nombres, valores, color=colores, alpha=0.7)
        ax3.set_title(f'Factores de Decisión: {decision_info.get("decision", "MANTENER")}', fontweight='bold')
        ax3.set_ylabel('Puntaje')
        ax3.axhline(y=0, color='black', linewidth=0.5)
        
        # Añadir valores en barras
        for bar, valor in zip(bars, valores):
            height = bar.get_height()
            ax3.text(bar.get_x() + bar.get_width()/2, height,
                    f'{valor:+.2f}', ha='center', va='bottom' if height >= 0 else 'top')
    else:
        ax3.text(0.5, 0.5, 'Sin datos de factores', ha='center', va='center')
        ax3.set_title('Factores de Decisión', fontweight='bold')
    
    ax3.grid(True, alpha=0.3, axis='y')
    ax3.tick_params(axis='x', rotation=45)
    
    # Gráfico 4: Predicción de precio
    ax4 = plt.subplot(3, 3, 4)
    
    if len(df_crypto) > 0:
        # Últimos 30 días para contexto
        ultimos_dias = min(30, len(df_crypto))
        fechas_historicas = df_crypto.index[-ultimos_dias:]
        precios_historicos = df_crypto['Close'].values[-ultimos_dias:]
        
        ax4.plot(fechas_historicas, precios_historicos, 'b-', label='Histórico', linewidth=2)
        
        # Punto de predicción
        fecha_futura = fechas_historicas[-1] + timedelta(days=1)
        prediccion_final = prediccion.get('prediccion_final', current_price)
        intervalo = prediccion.get('intervalo_confianza', (prediccion_final*0.9, prediccion_final*1.1))
        
        ax4.plot(fecha_futura, prediccion_final, 'ro', markersize=10, label='Predicción')
        ax4.errorbar(fecha_futura, prediccion_final, 
                    yerr=[[prediccion_final - intervalo[0]], [intervalo[1] - prediccion_final]], 
                    fmt='none', ecolor='red', capsize=5)
    
    ax4.set_title('Predicción de Precio (Próximo día)', fontweight='bold')
    ax4.set_xlabel('Fecha')
    ax4.set_ylabel('Precio ($)')
    if len(df_crypto) > 0:
        ax4.legend()
    ax4.grid(True, alpha=0.3)
    ax4.tick_params(axis='x', rotation=45)
    
    # Gráfico 5: Distribución de precios
    ax5 = plt.subplot(3, 3, 5)
    if 'Close' in df_crypto.columns and len(df_crypto['Close'].dropna()) > 0:
        ax5.hist(df_crypto['Close'].dropna(), bins=20, alpha=0.7, color='skyblue', edgecolor='black')
        ax5.axvline(x=current_price, color='red', linestyle='--', linewidth=2, label='Precio Actual')
        ax5.axvline(x=estadisticas.get('media', 0), color='green', linestyle='--', linewidth=2, label='Media')
        ax5.set_title('Distribución de Precios', fontweight='bold')
        ax5.set_xlabel('Precio ($)')
        ax5.set_ylabel('Frecuencia')
        ax5.legend()
    else:
        ax5.text(0.5, 0.5, 'Sin datos para histograma', ha='center', va='center')
        ax5.set_title('Distribución de Precios', fontweight='bold')
    ax5.grid(True, alpha=0.3)
    
    # Gráfico 6: Métricas clave
    ax6 = plt.subplot(3, 3, 6)
    ax6.axis('off')
    
    # Texto con métricas
    precio_actual_str = f"${current_price:,.2f}" if current_price > 0 else "N/A"
    tendencia_str = tendencia if tendencia else "N/A"
    precio_min_str = f"${estadisticas.get('precio_min', 0):,.2f}" if estadisticas.get('precio_min', 0) > 0 else "N/A"
    precio_max_str = f"${estadisticas.get('precio_max', 0):,.2f}" if estadisticas.get('precio_max', 0) > 0 else "N/A"
    media_str = f"${estadisticas.get('media', 0):,.2f}" if estadisticas.get('media', 0) > 0 else "N/A"
    mediana_str = f"${estadisticas.get('mediana', 0):,.2f}" if estadisticas.get('mediana', 0) > 0 else "N/A"
    
    # Calcular volatilidad porcentual
    media_val = estadisticas.get('media', 1)
    desviacion_val = estadisticas.get('desviacion', 0)
    volatilidad_pct = (desviacion_val / max(media_val, 0.0001)) * 100 if media_val > 0 else 0
    
    texto_metricas = f"""
    MÉTRICAS CLAVE - {nombre_cripto}
    {'='*40}
    
    📈 PRECIO ACTUAL: {precio_actual_str}
    📊 TENDENCIA: {tendencia_str}
    
    📉 PRECIO MÍNIMO: {precio_min_str}
    📈 PRECIO MÁXIMO: {precio_max_str}
    📐 MEDIA: {media_str}
    🎯 MEDIANA: {mediana_str}
    📊 VOLATILIDAD: {volatilidad_pct:.1f}%
    
    🔮 PREDICCIÓN (24h): ${prediccion.get('prediccion_final', 0):,.2f}
    📈 CAMBIO ESPERADO: {prediccion.get('cambio_porcentual', 0):+.1f}%
    🎯 INTERVALO CONFIANZA: ${prediccion.get('intervalo_confianza', (0, 0))[0]:,.2f} - ${prediccion.get('intervalo_confianza', (0, 0))[1]:,.2f}
    
    ⚡ DECISIÓN: {decision_info.get('decision', 'MANTENER')}
    🎯 CONFIANZA: {decision_info.get('confianza', 0.5)*100:.0f}%
    📊 PUNTAJE: {decision_info.get('puntaje', 0):+.2f}
    
    📋 DATOS:
    • Registros originales: {estadisticas.get('count_original', 0)}
    • Registros limpios: {estadisticas.get('count_limpio', 0)}
    """
    
    # Añadir rango de fechas si hay datos
    if len(df_crypto) > 0:
        try:
            fecha_min = df_crypto.index.min().strftime('%d/%m/%Y')
            fecha_max = df_crypto.index.max().strftime('%d/%m/%Y')
            texto_metricas += f"• Rango analizado: {fecha_min} - {fecha_max}\n"
        except:
            texto_metricas += "• Rango analizado: N/A\n"
    
    ax6.text(0.05, 0.95, texto_metricas, fontsize=9, fontfamily='monospace',
            verticalalignment='top', bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
    
    # Gráfico 7: Rango diario (velas simplificadas)
    ax7 = plt.subplot(3, 3, 7)
    
    if 'Open' in df_crypto.columns and 'High' in df_crypto.columns and 'Low' in df_crypto.columns and len(df_crypto) > 0:
        # Mostrar últimos 20 días
        ultimos_dias = min(20, len(df_crypto))
        datos_recientes = df_crypto.tail(ultimos_dias)
        
        for i, (fecha, fila) in enumerate(datos_recientes.iterrows()):
            # Línea de alto-bajo
            ax7.plot([i, i], [fila['Low'], fila['High']], color='black', linewidth=1)
            
            # Caja de apertura-cierre
            color = 'green' if fila['Close'] >= fila['Open'] else 'red'
            ax7.plot([i-0.3, i+0.3], [fila['Open'], fila['Open']], color=color, linewidth=3)
            ax7.plot([i-0.3, i+0.3], [fila['Close'], fila['Close']], color=color, linewidth=3)
            
            # Rellenar si es necesario
            if abs(fila['Close'] - fila['Open']) > 0:
                ax7.fill_between([i-0.3, i+0.3], 
                                [fila['Open'], fila['Open']], 
                                [fila['Close'], fila['Close']], 
                                color=color, alpha=0.3)
        
        # Configurar etiquetas de eje x
        if len(datos_recientes) > 5:
            step = len(datos_recientes) // 5
            indices = list(range(0, len(datos_recientes), step))
            fechas = [datos_recientes.index[i].strftime('%d/%m') for i in indices]
            ax7.set_xticks(indices)
            ax7.set_xticklabels(fechas)
    
    ax7.set_title('Gráfico de Velas (Últimos 20 días)', fontweight='bold')
    ax7.set_xlabel('Fecha')
    ax7.set_ylabel('Precio ($)')
    ax7.grid(True, alpha=0.3)
    
    # Gráfico 8: Análisis de riesgo
    ax8 = plt.subplot(3, 3, 8)
    
    # Componentes de riesgo
    categorias_riesgo = ['Volatilidad', 'Posición\nRelativa', 'Tendencia', 'Confianza\nPredicción']
    
    # Calcular valores de riesgo (0-10, menor es mejor)
    volatilidad_score = min(10, volatilidad_pct / 10)  # Convertir % a puntaje 0-10
    
    precio_min = estadisticas.get('precio_min', current_price)
    precio_max = estadisticas.get('precio_max', current_price)
    if precio_max > precio_min and current_price > 0:
        posicion_rel = (current_price - precio_min) / (precio_max - precio_min)
        posicion_score = abs(posicion_rel - 0.5) * 20  # Más extremo = más riesgo
    else:
        posicion_score = 5
    
    if tendencia == 'ESTABLE':
        tendencia_score = 5
    elif tendencia == 'ALTA':
        tendencia_score = 3  # Tendencia alcista = menos riesgo
    elif tendencia == 'BAJA':
        tendencia_score = 7  # Tendencia bajista = más riesgo
    else:
        tendencia_score = 5
    
    confianza_score = 10 - decision_info.get('confianza', 0.5) * 10
    
    valores_riesgo = [volatilidad_score, posicion_score, tendencia_score, confianza_score]
    colores_riesgo = ['orange' if x > 6 else 'yellow' if x > 3 else 'lightgreen' for x in valores_riesgo]
    
    bars = ax8.bar(categorias_riesgo, valores_riesgo, color=colores_riesgo, alpha=0.7)
    ax8.set_title('Análisis de Riesgo', fontweight='bold')
    ax8.set_ylabel('Puntaje de Riesgo (0-10)')
    ax8.set_ylim(0, 10)
    ax8.axhline(y=5, color='red', linestyle='--', alpha=0.5)
    
    # Añadir valores en barras
    for bar, valor in zip(bars, valores_riesgo):
        ax8.text(bar.get_x() + bar.get_width()/2, bar.get_height(),
                f'{valor:.1f}', ha='center', va='bottom', fontweight='bold')
    
    ax8.grid(True, alpha=0.3, axis='y')
    
    # Gráfico 9: Recomendación visual
    ax9 = plt.subplot(3, 3, 9)
    ax9.axis('off')
    
    # Crear indicador visual de decisión
    decision = decision_info.get('decision', 'MANTENER')
    confianza = decision_info.get('confianza', 0.5)
    puntaje = decision_info.get('puntaje', 0)
    
    # Color basado en decisión
    if 'COMPRAR' in decision:
        color_fondo = 'lightgreen'
        color_texto = 'darkgreen'
        icono = '📈'
        accion = 'COMPRA'
    elif 'VENDER' in decision:
        color_fondo = 'lightcoral'
        color_texto = 'darkred'
        icono = '📉'
        accion = 'VENTA'
    else:
        color_fondo = 'lightyellow'
        color_texto = 'goldenrod'
        icono = '⚖️'
        accion = 'MANTENER'
    
    # Indicador de confianza (barra)
    ax9.add_patch(plt.Rectangle((0.1, 0.6), 0.8, 0.2, 
                               facecolor='lightgray', edgecolor='black', alpha=0.5))
    ax9.add_patch(plt.Rectangle((0.1, 0.6), confianza * 0.8, 0.2,
                               facecolor=color_texto, alpha=0.7))
    
    # Texto de recomendación
    texto_recomendacion = f"""
    {icono} {accion} {'FUERTE' if 'FUERTE' in decision else ''}
    
    CONFIANZA: {confianza*100:.0f}%
    
    📊 PUNTAJE: {puntaje:+.2f}
    
    📋 RAZONES:
    """
    
    razones = decision_info.get('razones', [])
    for i, razon in enumerate(razones[:3]):  # Mostrar máximo 3 razones
        texto_recomendacion += f"\n• {razon}"
    
    if not razones:
        texto_recomendacion += "\n• Señales mixtas"
    
    ax9.text(0.5, 0.4, texto_recomendacion, fontsize=10, fontweight='bold',
            color=color_texto, ha='center', va='center',
            bbox=dict(boxstyle='round', facecolor=color_fondo, alpha=0.8))
    
    # Barra de fuerza de señal
    ax9.text(0.1, 0.9, 'BAJA', ha='left', va='center', fontsize=8)
    ax9.text(0.9, 0.9, 'ALTA', ha='right', va='center', fontsize=8)
    ax9.text(0.5, 0.85, 'CONFIANZA', ha='center', va='center', fontsize=9, fontweight='bold')
    
    plt.tight_layout()
    plt.show()

def mostrar_resumen_consola(resultados: list):
    """
    Muestra resumen tabular en consola con formato mejorado
    """
    print("\n" + "="*120)
    print("RESUMEN DE ANÁLISIS DE CRIPTOMONEDAS".center(120))
    print("="*120)
    
    if not resultados:
        print("No hay datos para mostrar".center(120))
        return
    
    # Encabezado de la tabla
    print(f"{'CRIPTO':<15} {'PRECIO':>12} {'TENDENCIA':>12} {'MEDIA':>12} {'PREDICCIÓN':>12} {'CAMBIO %':>10} {'DECISIÓN':>15} {'CONFIANZA':>10}")
    print("-"*120)
    
    for resultado in resultados:
        if not resultado.get('success', False):
            continue
            
        cripto = resultado.get('cripto', 'N/A')
        precio = resultado.get('precio_actual', 0)
        tendencia = resultado.get('tendencia', 'N/A')
        media = resultado.get('estadisticas', {}).get('media', 0)
        prediccion = resultado.get('prediccion', {}).get('prediccion_final', 0)
        cambio = resultado.get('prediccion', {}).get('cambio_porcentual', 0)
        decision = resultado.get('decision_info', {}).get('decision', 'MANTENER')
        confianza = resultado.get('decision_info', {}).get('confianza', 0.5)
        
        # Colores para tendencia
        if tendencia == 'ALTA':
            tendencia_str = f"\033[92m{tendencia:>12}\033[0m"  # Verde
        elif tendencia == 'BAJA':
            tendencia_str = f"\033[91m{tendencia:>12}\033[0m"  # Rojo
        else:
            tendencia_str = f"\033[93m{tendencia:>12}\033[0m"  # Amarillo
        
        # Colores para decisión
        if 'COMPRAR' in decision:
            decision_str = f"\033[92m{decision:>15}\033[0m"  # Verde
        elif 'VENDER' in decision:
            decision_str = f"\033[91m{decision:>15}\033[0m"  # Rojo
        else:
            decision_str = f"\033[93m{decision:>15}\033[0m"  # Amarillo
        
        # Colores para cambio porcentual
        if cambio > 2:
            cambio_str = f"\033[92m{cambio:>+10.1f}%\033[0m"  # Verde
        elif cambio < -2:
            cambio_str = f"\033[91m{cambio:>+10.1f}%\033[0m"  # Rojo
        else:
            cambio_str = f"\033[93m{cambio:>+10.1f}%\033[0m"  # Amarillo
        
        print(f"{cripto:<15} ${precio:>11,.2f} {tendencia_str} ${media:>11,.2f} ${prediccion:>11,.2f} {cambio_str} {decision_str} {confianza*100:>9.0f}%")
    
    print("="*120)

def generar_recomendacion_general(resultados: list):
    """
    Genera recomendación general basada en todos los análisis
    """
    print("\n" + "="*80)
    print("RECOMENDACIÓN GENERAL DEL MERCADO".center(80))
    print("="*80)
    
    # Filtrar solo resultados exitosos
    resultados_exitosos = [r for r in resultados if r.get('success', False)]
    
    if len(resultados_exitosos) < 2:
        print("Se necesitan al menos 2 criptomonedas para una recomendación general")
        return
    
    # Calcular métricas agregadas
    puntajes = [r['decision_info']['puntaje'] for r in resultados_exitosos]
    decisiones = [r['decision_info']['decision'] for r in resultados_exitosos]
    cambios = [r['prediccion']['cambio_porcentual'] for r in resultados_exitosos]
    confianzas = [r['decision_info']['confianza'] for r in resultados_exitosos]
    
    # Contar decisiones
    compras_fuertes = sum(1 for d in decisiones if 'COMPRAR FUERTE' in d)
    compras = sum(1 for d in decisiones if 'COMPRAR' in d and 'FUERTE' not in d)
    ventas_fuertes = sum(1 for d in decisiones if 'VENDER FUERTE' in d)
    ventas = sum(1 for d in decisiones if 'VENDER' in d and 'FUERTE' not in d)
    mantener = sum(1 for d in decisiones if 'MANTENER' in d)
    
    # Métricas promedio
    puntaje_promedio = np.mean(puntajes) if puntajes else 0
    cambio_promedio = np.mean(cambios) if cambios else 0
    confianza_promedio = np.mean(confianzas) if confianzas else 0
    
    # Análisis de sentimiento
    sentimiento = "NEUTRO"
    if puntaje_promedio > 0.2:
        sentimiento = "MUY ALCISTA"
    elif puntaje_promedio > 0.1:
        sentimiento = "ALCISTA"
    elif puntaje_promedio < -0.2:
        sentimiento = "MUY BAJISTA"
    elif puntaje_promedio < -0.1:
        sentimiento = "BAJISTA"
    
    # Recomendación general
    if compras_fuertes + compras > ventas_fuertes + ventas + 2:
        recomendacion = "📈 AUMENTAR EXPOSICIÓN"
        explicacion = "La mayoría de las criptomonedas muestran señales de compra"
    elif ventas_fuertes + ventas > compras_fuertes + compras + 2:
        recomendacion = "📉 REDUCIR EXPOSICIÓN"
        explicacion = "La mayoría de las criptomonedas muestran señales de venta"
    else:
        recomendacion = "⚖️ MANTENER POSICIONES"
        explicacion = "El mercado muestra señales mixtas, mantener posiciones actuales"
    
    # Mostrar resultados
    print(f"\n📊 SENTIMIENTO DEL MERCADO: {sentimiento}")
    print(f"📈 PUNTAJE PROMEDIO: {puntaje_promedio:+.2f}")
    print(f"🎯 CONFIANZA PROMEDIO: {confianza_promedio*100:.0f}%")
    print(f"📊 CAMBIO ESPERADO PROMEDIO: {cambio_promedio:+.1f}%")
    
    print(f"\n📋 DISTRIBUCIÓN DE DECISIONES:")
    print(f"  🟢 COMPRAS FUERTES: {compras_fuertes}")
    print(f"  🟡 COMPRAS: {compras}")
    print(f"  🔴 VENTAS: {ventas}")
    print(f"  🔴 VENTAS FUERTES: {ventas_fuertes}")
    print(f"  ⚪ MANTENER: {mantener}")
    
    print(f"\n💡 RECOMENDACIÓN: {recomendacion}")
    print(f"   {explicacion}")
    
    # Mejores oportunidades
    print(f"\n💎 MEJORES OPORTUNIDADES:")
    
    # Mejor compra
    compras_filtradas = [r for r in resultados_exitosos if 'COMPRAR' in r['decision_info']['decision']]
    if compras_filtradas:
        mejor_compra = max(compras_filtradas, key=lambda x: x['decision_info']['puntaje'])
        print(f"  🟢 MEJOR COMPRA: {mejor_compra['cripto']}")
        print(f"     Precio: ${mejor_compra['precio_actual']:,.2f}")
        print(f"     Cambio esperado: {mejor_compra['prediccion']['cambio_porcentual']:+.1f}%")
        print(f"     Confianza: {mejor_compra['decision_info']['confianza']*100:.0f}%")
    
    # Mejor venta
    ventas_filtradas = [r for r in resultados_exitosos if 'VENDER' in r['decision_info']['decision']]
    if ventas_filtradas:
        mejor_venta = min(ventas_filtradas, key=lambda x: x['decision_info']['puntaje'])
        print(f"  🔴 MEJOR VENTA: {mejor_venta['cripto']}")
        print(f"     Precio: ${mejor_venta['precio_actual']:,.2f}")
        print(f"     Cambio esperado: {mejor_venta['prediccion']['cambio_porcentual']:+.1f}%")
        print(f"     Confianza: {mejor_venta['decision_info']['confianza']*100:.0f}%")
    
    if not compras_filtradas and not ventas_filtradas:
        print("  ⚪ No hay oportunidades claras de compra/venta")
    
    print("\n⚠️ ADVERTENCIA: Este análisis es informativo. Invierte bajo tu propio riesgo.")
    print("="*80)

def exportar_resultados(resultados: list, formato: str = 'csv'):
    """
    Exporta resultados a archivo
    """
    if not resultados:
        print("❌ No hay resultados para exportar")
        return None
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    # Crear directorio si no existe
    os.makedirs("resultados", exist_ok=True)
    
    if formato.lower() == 'csv':
        import csv
        
        archivo = f"resultados/analisis_{timestamp}.csv"
        
        try:
            with open(archivo, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                
                # Encabezado
                writer.writerow(['Cripto', 'Fecha_Analisis', 'Precio_Actual', 'Tendencia', 'Media', 
                               'Prediccion', 'Cambio_%', 'Decision', 'Confianza_%', 'Puntaje',
                               'Rango_Inferior', 'Rango_Superior', 'Volatilidad_%'])
                
                # Datos - solo resultados exitosos
                for r in resultados:
                    if not r.get('success', False):
                        continue
                        
                    writer.writerow([
                        r.get('cripto', 'N/A'),
                        r.get('fecha_analisis', datetime.now()).strftime('%Y-%m-%d %H:%M:%S'),
                        f"{r.get('precio_actual', 0):.2f}",
                        r.get('tendencia', 'N/A'),
                        f"{r.get('estadisticas', {}).get('media', 0):.2f}",
                        f"{r.get('prediccion', {}).get('prediccion_final', 0):.2f}",
                        f"{r.get('prediccion', {}).get('cambio_porcentual', 0):.2f}",
                        r.get('decision_info', {}).get('decision', 'MANTENER'),
                        f"{r.get('decision_info', {}).get('confianza', 0.5)*100:.0f}",
                        f"{r.get('decision_info', {}).get('puntaje', 0):.3f}",
                        f"{r.get('prediccion', {}).get('intervalo_confianza', (0, 0))[0]:.2f}",
                        f"{r.get('prediccion', {}).get('intervalo_confianza', (0, 0))[1]:.2f}",
                        f"{r.get('estadisticas', {}).get('desviacion', 0)/max(r.get('estadisticas', {}).get('media', 0.0001), 0.0001)*100:.1f}"
                    ])
            
            print(f"\n✅ Resultados exportados a: {archivo}")
            return archivo
            
        except Exception as e:
            print(f"❌ Error exportando CSV: {str(e)}")
            import traceback
            traceback.print_exc()
            return None
    
    elif formato.lower() == 'json':
        import json
        
        archivo = f"resultados/analisis_{timestamp}.json"
        
        try:
            # Convertir a formato serializable
            resultados_serializable = []
            for r in resultados:
                if not r.get('success', False):
                    continue
                    
                r_copy = r.copy()
                r_copy['fecha_analisis'] = r_copy['fecha_analisis'].strftime('%Y-%m-%d %H:%M:%S')
                # Remover dataframe para hacerlo serializable
                if 'dataframe' in r_copy:
                    del r_copy['dataframe']
                resultados_serializable.append(r_copy)
            
            with open(archivo, 'w', encoding='utf-8') as f:
                json.dump(resultados_serializable, f, indent=2, ensure_ascii=False)
            
            print(f"\n✅ Resultados exportados a: {archivo}")
            return archivo
            
        except Exception as e:
            print(f"❌ Error exportando JSON: {str(e)}")
            import traceback
            traceback.print_exc()
            return None
    
    else:
        print(f"❌ Formato no soportado: {formato}")
        return None

def analisis_rapido_cripto(nombre_cripto: str, carpeta_data: str = "data") -> dict:
    """
    Función rápida para analizar una sola criptomoneda
    """
    try:
        # Importar datos
        df = importar_base_cripto(nombre_cripto, carpeta_data)
        
        if df.empty or len(df) < 10:
            return {
                'cripto': nombre_cripto,
                'error': "Datos insuficientes",
                'success': False,
                'fecha_analisis': datetime.now()
            }
        
        # Validar dataframe
        if not validar_dataframe(df, nombre_cripto):
            return {
                'cripto': nombre_cripto,
                'error': "Datos inválidos o insuficientes",
                'success': False,
                'fecha_analisis': datetime.now()
            }
        
        # Extraer tendencia
        precio_actual, tendencia = extraer_tendencias_offline(df)
        
        # Calcular estadísticas
        estadisticas = limpieza_datos(df)
        
        # Predecir precio
        prediccion = predecir_precio(df)
        
        # Tomar decisión
        decision_info = tomar_desiciones(precio_actual, estadisticas, prediccion, tendencia)
        
        return {
            'cripto': nombre_cripto,
            'fecha_analisis': datetime.now(),
            'precio_actual': precio_actual,
            'tendencia': tendencia,
            'estadisticas': estadisticas,
            'prediccion': prediccion,
            'decision_info': decision_info,
            'dataframe': df.copy(),  # Incluir dataframe para visualización
            'success': True
        }
        
    except Exception as e:
        print(f"❌ Error en análisis de {nombre_cripto}: {str(e)}")
        import traceback
        traceback.print_exc()
        return {
            'cripto': nombre_cripto,
            'error': str(e),
            'success': False,
            'fecha_analisis': datetime.now()
        }

# Función adicional para análisis por lotes
def analisis_lote_criptos(lista_criptos: list, carpeta_data: str = "data", mostrar_resumen: bool = True) -> list:
    """
    Analiza múltiples criptomonedas y devuelve resultados
    """
    resultados = []
    
    print(f"\n🔍 Analizando {len(lista_criptos)} criptomonedas...")
    
    for i, cripto in enumerate(lista_criptos, 1):
        print(f"\n[{i}/{len(lista_criptos)}] Analizando: {cripto}")
        resultado = analisis_rapido_cripto(cripto, carpeta_data)
        resultados.append(resultado)
        
        if resultado.get('success'):
            print(f"   ✅ {cripto}: ${resultado['precio_actual']:,.2f} - {resultado['tendencia']} - {resultado['decision_info']['decision']}")
        else:
            print(f"   ❌ {cripto}: Error - {resultado.get('error', 'Desconocido')}")
    
    if mostrar_resumen and any(r.get('success', False) for r in resultados):
        mostrar_resumen_consola([r for r in resultados if r.get('success', False)])
        generar_recomendacion_general(resultados)
    
    return resultados
  
# ==============================
# FUNCIONES DE GESTIÓN DE ARCHIVOS CSV
# ==============================

def verificar_formato_csv(df: pd.DataFrame) -> tuple:
    """
    Verifica si un DataFrame tiene el formato correcto para nuestro análisis
    Retorna (es_valido, mensaje_error, columnas_faltantes)
    """
    columnas_requeridas = ['Date', 'Close']
    columnas_opcionales = ['Open', 'High', 'Low', 'Volume', 'Change']
    
    # Verificar columnas requeridas
    columnas_faltantes = []
    for col in columnas_requeridas:
        if col not in df.columns:
            columnas_faltantes.append(col)
    
    if columnas_faltantes:
        return False, f"Columnas requeridas faltantes: {', '.join(columnas_faltantes)}", columnas_faltantes
    
    # Verificar que Date sea datetime
    try:
        # Intentar convertir a datetime con formato dd.mm.yyyy
        df['Date'] = pd.to_datetime(df['Date'], format='%d.%m.%Y', errors='coerce')
        if df['Date'].isnull().any():
            return False, "La columna 'Date' contiene fechas inválidas o en formato incorrecto", []
    except:
        return False, "Error al procesar fechas en la columna 'Date'", []
    
    # Verificar que Close sea numérico (manejar comas como separador decimal)
    try:
        # Convertir comas a puntos y eliminar caracteres no numéricos
        if df['Close'].dtype == 'object':
            df['Close'] = df['Close'].astype(str).str.replace(',', '.').str.replace(' ', '')
        df['Close'] = pd.to_numeric(df['Close'], errors='coerce')
        if df['Close'].isnull().any():
            return False, "La columna 'Close' contiene valores no numéricos", []
    except:
        return False, "Error al procesar valores en 'Close'", []
    
    return True, "Formato válido", []

def procesar_csv_subido(ruta_archivo: str, nombre_cripto: str = None) -> dict:
    """
    Procesa un archivo CSV subido y lo prepara para guardar
    """
    try:
        print(f"\n📁 Procesando archivo: {ruta_archivo}")
        
        # Leer el archivo con diferentes codificaciones
        encodings = ['utf-8-sig', 'latin-1', 'iso-8859-1', 'cp1252', 'utf-8']
        df = None
        
        for encoding in encodings:
            try:
                # Intentar leer como CSV con delimitador automático
                df = pd.read_csv(ruta_archivo, encoding=encoding, delimiter=None, engine='python')
                print(f"✅ Codificación detectada: {encoding}")
                break
            except (UnicodeDecodeError, pd.errors.ParserError) as e:
                print(f"❌ Error con encoding {encoding}: {str(e)}")
                continue
        
        if df is None:
            return {
                'success': False,
                'message': "No se pudo leer el archivo. Codificación no compatible.",
                'df': None
            }
        
        print(f"📊 Columnas originales: {list(df.columns)}")
        print(f"📊 Primeras filas:\n{df.head()}")
        
        # Limpiar nombres de columnas
        df.columns = df.columns.str.strip().str.replace('﻿', '').str.replace('"', '')
        
        # Si solo hay una columna, intentar separar por punto y coma
        if len(df.columns) == 1 and ';' in df.iloc[0, 0]:
            print("⚠️ Detectado CSV con separador de punto y coma, reparseando...")
            df = pd.read_csv(ruta_archivo, encoding=encoding, sep=';')
            df.columns = df.columns.str.strip().str.replace('﻿', '').str.replace('"', '')
        
        # Mapear nombres de columnas comunes
        mapeo_columnas = {}
        for col in df.columns:
            col_lower = str(col).lower().strip()
            col_clean = col.replace('"', '').strip()
            
            if 'fecha' in col_lower or 'date' in col_lower or 'time' in col_lower:
                mapeo_columnas[col_clean] = 'Date'
            elif 'close' in col_lower or 'último' in col_lower or 'last' in col_lower or 'price' in col_lower or 'precio' in col_lower:
                mapeo_columnas[col_clean] = 'Close'
            elif 'open' in col_lower or 'apertura' in col_lower:
                mapeo_columnas[col_clean] = 'Open'
            elif 'high' in col_lower or 'máximo' in col_lower or 'max' in col_lower or 'alto' in col_lower:
                mapeo_columnas[col_clean] = 'High'
            elif 'low' in col_lower or 'mínimo' in col_lower or 'min' in col_lower or 'bajo' in col_lower:
                mapeo_columnas[col_clean] = 'Low'
            elif 'volume' in col_lower or 'volumen' in col_lower or 'vol' in col_lower:
                mapeo_columnas[col_clean] = 'Volume'
            elif 'change' in col_lower or 'cambio' in col_lower or '%' in col_lower or 'var' in col_lower:
                mapeo_columnas[col_clean] = 'Change'
        
        if mapeo_columnas:
            print(f"🔧 Mapeo de columnas aplicado: {mapeo_columnas}")
            df = df.rename(columns=mapeo_columnas)
        
        # Limpiar y convertir datos numéricos (quitar comas, puntos, etc.)
        columnas_numericas = ['Close', 'Open', 'High', 'Low', 'Volume', 'Change']
        for col in columnas_numericas:
            if col in df.columns:
                # Si es string, limpiar caracteres no numéricos excepto punto decimal y signo negativo
                if df[col].dtype == 'object':
                    df[col] = df[col].astype(str).str.replace(',', '.')
                    
                    # Para volumen, manejar "M" (millones) y "K" (miles)
                    if col == 'Volume':
                        def convertir_volumen(x):
                            try:
                                x = str(x).upper().replace(' ', '')
                                if 'M' in x:
                                    return float(x.replace('M', '')) * 1000000
                                elif 'K' in x:
                                    return float(x.replace('K', '')) * 1000
                                else:
                                    return float(x)
                            except:
                                return 0.0
                        
                        df[col] = df[col].apply(convertir_volumen)
                    else:
                        # Para otras columnas, quitar todo excepto números, punto y signo negativo
                        df[col] = df[col].str.replace(r'[^\d\.\-]', '', regex=True)
                        df[col] = pd.to_numeric(df[col], errors='coerce')
        
        # Verificar formato
        es_valido, mensaje, columnas_faltantes = verificar_formato_csv(df)
        
        if not es_valido:
            return {
                'success': False,
                'message': mensaje,
                'df': None,
                'columnas_faltantes': columnas_faltantes
            }
        
        # Ordenar por fecha (más antiguo primero)
        df = df.sort_values('Date')
        
        # Eliminar duplicados de fecha
        df = df.drop_duplicates(subset=['Date'], keep='last')
        
        # Resetear índice
        df = df.reset_index(drop=True)
        
        print(f"✅ Archivo procesado correctamente")
        print(f"   📊 Registros: {len(df)}")
        print(f"   📅 Rango: {df['Date'].min().date()} - {df['Date'].max().date()}")
        print(f"   📈 Columnas finales: {list(df.columns)}")
        
        return {
            'success': True,
            'message': f"Archivo válido. {len(df)} registros procesados.",
            'df': df,
            'rango_fechas': f"{df['Date'].min().date()} - {df['Date'].max().date()}"
        }
        
    except Exception as e:
        print(f"❌ Error procesando archivo: {str(e)}")
        import traceback
        traceback.print_exc()
        return {
            'success': False,
            'message': f"Error procesando archivo: {str(e)}",
            'df': None
        }

def guardar_csv_cripto(df: pd.DataFrame, nombre_cripto: str, carpeta_data: str = "data") -> bool:
    """
    Guarda un DataFrame como archivo CSV para una criptomoneda específica
    """
    try:
        # Asegurar que la carpeta existe
        os.makedirs(carpeta_data, exist_ok=True)
        
        # Definir ruta del archivo
        ruta_archivo = os.path.join(carpeta_data, f"{nombre_cripto}.csv")
        
        # Crear copia para no modificar el original
        df_guardar = df.copy()
        
        # Asegurar que tenemos las columnas necesarias
        columnas_necesarias = ['Date', 'Open', 'High', 'Low', 'Close', 'Volume', 'Change']
        
        # Si no existe Open, crear usando Close (si está disponible)
        if 'Open' not in df_guardar.columns and 'Close' in df_guardar.columns:
            df_guardar['Open'] = df_guardar['Close'].shift(1)
            # Para la primera fila, usar el valor de Close
            if not df_guardar['Open'].isnull().all():
                df_guardar.loc[0, 'Open'] = df_guardar.loc[0, 'Close']
        
        # Si no existe High, crear usando Open y Close
        if 'High' not in df_guardar.columns:
            if 'Open' in df_guardar.columns and 'Close' in df_guardar.columns:
                df_guardar['High'] = df_guardar[['Open', 'Close']].max(axis=1)
            else:
                df_guardar['High'] = df_guardar['Close']
        
        # Si no existe Low, crear usando Open y Close
        if 'Low' not in df_guardar.columns:
            if 'Open' in df_guardar.columns and 'Close' in df_guardar.columns:
                df_guardar['Low'] = df_guardar[['Open', 'Close']].min(axis=1)
            else:
                df_guardar['Low'] = df_guardar['Close']
        
        # Si no existe Volume, crear con ceros
        if 'Volume' not in df_guardar.columns:
            df_guardar['Volume'] = 0
        
        # Si no existe Change, calcular usando Close
        if 'Change' not in df_guardar.columns and 'Close' in df_guardar.columns:
            df_guardar['Change'] = df_guardar['Close'].pct_change() * 100
        
        # Ordenar por fecha (más antiguo primero)
        df_guardar = df_guardar.sort_values('Date')
        
        # Formatear fecha como dd.mm.yyyy (formato europeo como en tu ejemplo)
        df_guardar['Date'] = pd.to_datetime(df_guardar['Date']).dt.strftime('%d.%m.%Y')
        
        # Formatear números con comas como separador decimal (formato europeo)
        columnas_numericas = ['Open', 'High', 'Low', 'Close']
        for col in columnas_numericas:
            if col in df_guardar.columns:
                df_guardar[col] = df_guardar[col].apply(lambda x: f"{x:,.3f}".replace(',', 'X').replace('.', ',').replace('X', '.') if not pd.isna(x) else "")
        
        # Formatear Volume (mostrar en millones con M)
        if 'Volume' in df_guardar.columns:
            df_guardar['Volume'] = df_guardar['Volume'].apply(
                lambda x: f"{x/1000000:,.2f}M".replace(',', 'X').replace('.', ',').replace('X', '.') if x >= 1000000 else f"{x/1000:,.2f}K".replace(',', 'X').replace('.', ',').replace('X', '.')
            )
        
        # Formatear Change como porcentaje con comas
        if 'Change' in df_guardar.columns:
            df_guardar['Change'] = df_guardar['Change'].apply(
                lambda x: f"{x:+,.2f}%".replace(',', 'X').replace('.', ',').replace('X', '.') if not pd.isna(x) else "0,00%"
            )
        
        # Ordenar columnas en el orden correcto
        columnas_finales = ['Date', 'Open', 'High', 'Low', 'Close', 'Volume', 'Change']
        df_guardar = df_guardar.reindex(columns=[col for col in columnas_finales if col in df_guardar.columns])
        
        # Guardar como CSV con codificación correcta y punto y coma como separador
        df_guardar.to_csv(ruta_archivo, index=False, encoding='utf-8-sig', sep=',')
        
        print(f"✅ Archivo guardado: {ruta_archivo}")
        print(f"   📊 Registros guardados: {len(df_guardar)}")
        print(f"   📅 Formato de fecha: dd.mm.yyyy")
        print(f"   🔢 Formato numérico: europeo (coma como decimal)")
        
        return True
        
    except Exception as e:
        print(f"❌ Error guardando archivo: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def obtener_criptos_disponibles_para_subir(carpeta_data: str = "data") -> list:
    """
    Obtiene lista de criptomonedas disponibles + opción para nueva
    """
    criptos = listar_criptomonedas_disponibles(carpeta_data)
    
    # Añadir opción para crear nueva criptomoneda
    criptos_con_nueva = criptos.copy()
    criptos_con_nueva.insert(0, "[NUEVA CRIPTOMONEDA]")
    
    return criptos_con_nueva
  
# ==============================
# FUNCIONES DE EXPORTACIÓN COMPLETAS (VERSIÓN MEJORADA CON TODOS LOS GRÁFICOS)
# ==============================

def exportar_a_pdf(resultados: list, archivo_pdf: str = None):
    """
    Exporta resultados a un archivo PDF incluyendo TODOS los gráficos que se ven en la aplicación
    """
    try:
        import os
        import tempfile
        import matplotlib.pyplot as plt
        import matplotlib
        from datetime import datetime
        matplotlib.use('Agg')  # Usar backend no interactivo
        
        # Filtrar solo resultados exitosos con datos
        resultados_exitosos = [r for r in resultados if r.get('success', False) and r.get('dataframe') is not None]
        
        if not resultados_exitosos:
            print("❌ No hay resultados exitosos con datos para exportar")
            # Intentar exportar sin gráficos
            resultados_exitosos_sin_graficos = [r for r in resultados if r.get('success', False)]
            if resultados_exitosos_sin_graficos:
                print("⚠️ Exportando sin gráficos...")
                return exportar_a_pdf_sin_graficos(resultados_exitosos_sin_graficos, archivo_pdf)
            return None
        
        # Si no se especifica archivo, crear uno por defecto
        if archivo_pdf is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            archivo_pdf = f"resultados/analisis_completo_con_graficos_{timestamp}.pdf"
        
        # Crear directorio si no existe
        os.makedirs(os.path.dirname(archivo_pdf) if os.path.dirname(archivo_pdf) else '.', exist_ok=True)
        
        # Verificar si ReportLab está disponible
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.platypus import SimpleDocTemplate
            import reportlab
            REPORTLAB_DISPONIBLE = True
            print(f"✅ ReportLab versión {reportlab.__version__} disponible")
        except ImportError:
            REPORTLAB_DISPONIBLE = False
            print("⚠️ ReportLab no está instalado. Generando TXT como alternativa...")
            archivo_txt = archivo_pdf.replace('.pdf', '.txt')
            return generar_txt_como_alternativa(resultados_exitosos, archivo_txt)
        
        print(f"📊 Generando PDF con TODOS los gráficos para {len(resultados_exitosos)} criptomonedas...")
        
        # Crear directorio temporal para imágenes
        temp_dir = tempfile.mkdtemp()
        
        try:
            # Generar imágenes para cada criptomoneda (INCLUYENDO TODOS LOS GRÁFICOS)
            imagenes_por_cripto = {}
            
            for res in resultados_exitosos:
                cripto = res['cripto']
                df = res['dataframe']
                
                if df is not None and not df.empty:
                    print(f"  📈 Generando TODOS los gráficos para {cripto}...")
                    imagenes = crear_todos_los_graficos_para_pdf(df, cripto, res, temp_dir)
                    if imagenes:
                        imagenes_por_cripto[cripto] = imagenes
            
            # Generar PDF con las imágenes
            resultado = generar_pdf_con_todos_los_graficos(resultados_exitosos, imagenes_por_cripto, archivo_pdf, temp_dir)
            
            if resultado:
                print(f"✅ PDF con TODOS los gráficos generado exitosamente: {resultado}")
            else:
                print("⚠️ No se pudo generar PDF con gráficos. Intentando sin gráficos...")
                resultado = exportar_a_pdf_sin_graficos(resultados_exitosos, archivo_pdf)
            
            return resultado
            
        finally:
            # Limpiar archivos temporales
            try:
                import shutil
                shutil.rmtree(temp_dir)
                print(f"🧹 Directorio temporal limpiado: {temp_dir}")
            except:
                pass
        
    except Exception as e:
        print(f"❌ Error en exportar_a_pdf: {str(e)}")
        import traceback
        traceback.print_exc()
        
        # Intentar TXT como último recurso
        try:
            print("🔄 Intentando generar TXT como último recurso...")
            resultados_exitosos = [r for r in resultados if r.get('success', False)]
            archivo_txt = (archivo_pdf or f"resultados/analisis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt").replace('.pdf', '.txt')
            return generar_txt_como_alternativa(resultados_exitosos, archivo_txt)
        except:
            return None

def crear_todos_los_graficos_para_pdf(df, nombre_cripto, resultado, temp_dir):
    """
    Crea TODOS los gráficos que se ven en la aplicación para incluir en el PDF
    """
    import matplotlib.pyplot as plt
    import matplotlib
    matplotlib.use('Agg')
    import os
    import numpy as np
    
    imagenes = []
    
    try:
        # ===== 1. GRÁFICO DE PRECIO HISTÓRICO CON MEDIAS MÓVILES =====
        fig1 = plt.figure(figsize=(10, 6))
        ax1 = fig1.add_subplot(111)
        
        if len(df) > 0:
            ax1.plot(df.index, df['Close'], label='Precio de Cierre', linewidth=2, color='blue', alpha=0.7)
            
            # Calcular y plotear medias móviles (igual que en main.py)
            for periodo, color in [(7, 'orange'), (14, 'green'), (30, 'red')]:
                if len(df) >= periodo:
                    ma = df['Close'].rolling(window=periodo).mean()
                    ax1.plot(df.index, ma, label=f'MA{periodo}', linestyle='--', color=color, alpha=0.7)
        
        ax1.set_title(f'{nombre_cripto} - Precio Histórico', fontsize=14, fontweight='bold')
        ax1.set_xlabel('Fecha')
        ax1.set_ylabel('Precio ($)')
        if len(df) > 0:
            ax1.legend()
        ax1.grid(True, alpha=0.3)
        ax1.tick_params(axis='x', rotation=45)
        plt.tight_layout()
        
        # Guardar figura
        img_path1 = os.path.join(temp_dir, f'{nombre_cripto}_precio_historico.png')
        fig1.savefig(img_path1, dpi=150, bbox_inches='tight')
        imagenes.append(('Precio Histórico', img_path1))
        plt.close(fig1)
        
        # ===== 2. GRÁFICO DE VELAS SIMPLIFICADO (últimos 20 días) =====
        fig2 = plt.figure(figsize=(12, 6))
        ax2 = fig2.add_subplot(111)
        
        # Tomar últimos 20 días (igual que en main.py)
        df_reciente = df.tail(min(20, len(df))).copy()
        
        for i, (fecha, fila) in enumerate(df_reciente.iterrows()):
            # Línea de alto-bajo
            ax2.plot([i, i], [fila['Low'], fila['High']], color='black', linewidth=1)
            
            # Caja de apertura-cierre
            color = 'green' if fila['Close'] >= fila['Open'] else 'red'
            ax2.plot([i-0.3, i+0.3], [fila['Open'], fila['Open']], color=color, linewidth=3)
            ax2.plot([i-0.3, i+0.3], [fila['Close'], fila['Close']], color=color, linewidth=3)
            
            # Rellenar
            if abs(fila['Close'] - fila['Open']) > 0:
                ax2.fill_between([i-0.3, i+0.3], 
                               [fila['Open'], fila['Open']], 
                               [fila['Close'], fila['Close']], 
                               color=color, alpha=0.3)
        
        ax2.set_title(f'{nombre_cripto} - Gráfico de Velas (Últimos {len(df_reciente)} días)', 
                    fontsize=14, fontweight='bold')
        ax2.set_xlabel('Días')
        ax2.set_ylabel('Precio ($)')
        ax2.set_xticks(range(len(df_reciente)))
        ax2.set_xticklabels([d.strftime('%d/%m') for d in df_reciente.index], rotation=45)
        ax2.grid(True, alpha=0.3)
        plt.tight_layout()
        
        img_path2 = os.path.join(temp_dir, f'{nombre_cripto}_velas.png')
        fig2.savefig(img_path2, dpi=150, bbox_inches='tight')
        imagenes.append(('Gráfico de Velas', img_path2))
        plt.close(fig2)
        
        # ===== 3. GRÁFICO DE VOLUMEN CON PRECIO =====
        fig3 = plt.figure(figsize=(12, 6))
        ax3_1 = fig3.add_subplot(111)
        
        df_reciente_vol = df.tail(min(30, len(df))).copy()
        
        # Barras de volumen (igual que en main.py)
        ax3_1.bar(df_reciente_vol.index, df_reciente_vol['Volume'], alpha=0.7, color='blue', label='Volumen')
        ax3_1.set_xlabel('Fecha')
        ax3_1.set_ylabel('Volumen', color='blue')
        ax3_1.tick_params(axis='y', labelcolor='blue')
        
        # Precio en segundo eje
        ax3_2 = ax3_1.twinx()
        ax3_2.plot(df_reciente_vol.index, df_reciente_vol['Close'], 'r-', linewidth=2, label='Precio')
        ax3_2.set_ylabel('Precio ($)', color='red')
        ax3_2.tick_params(axis='y', labelcolor='red')
        
        plt.title(f'{nombre_cripto} - Volumen de Transacciones', fontsize=14, fontweight='bold')
        ax3_1.tick_params(axis='x', rotation=45)
        ax3_1.grid(True, alpha=0.3, axis='x')
        
        # Combinar leyendas
        lines1, labels1 = ax3_1.get_legend_handles_labels()
        lines2, labels2 = ax3_2.get_legend_handles_labels()
        ax3_1.legend(lines1 + lines2, labels1 + labels2, loc='upper left')
        
        plt.tight_layout()
        
        img_path3 = os.path.join(temp_dir, f'{nombre_cripto}_volumen.png')
        fig3.savefig(img_path3, dpi=150, bbox_inches='tight')
        imagenes.append(('Volumen y Precio', img_path3))
        plt.close(fig3)
        
        # ===== 4. DISTRIBUCIÓN DE PRECIOS (histograma) =====
        fig4 = plt.figure(figsize=(10, 6))
        ax4 = fig4.add_subplot(111)
        
        if 'Close' in df.columns and len(df['Close'].dropna()) > 0:
            ax4.hist(df['Close'].dropna(), bins=20, alpha=0.7, color='skyblue', edgecolor='black')
            
            precio_actual = resultado['precio_actual']
            media = df['Close'].mean()
            
            ax4.axvline(x=precio_actual, color='red', linestyle='--', linewidth=2, 
                        label=f'Actual: ${precio_actual:,.2f}')
            ax4.axvline(x=media, color='green', linestyle='--', linewidth=2, 
                        label=f'Media: ${media:,.2f}')
            
            ax4.set_title(f'{nombre_cripto} - Distribución de Precios', fontsize=14, fontweight='bold')
            ax4.set_xlabel('Precio ($)')
            ax4.set_ylabel('Frecuencia')
            ax4.legend()
        else:
            ax4.text(0.5, 0.5, 'Sin datos para histograma', ha='center', va='center')
            ax4.set_title('Distribución de Precios', fontweight='bold')
        
        ax4.grid(True, alpha=0.3)
        plt.tight_layout()
        
        img_path4 = os.path.join(temp_dir, f'{nombre_cripto}_distribucion.png')
        fig4.savefig(img_path4, dpi=150, bbox_inches='tight')
        imagenes.append(('Distribución de Precios', img_path4))
        plt.close(fig4)
        
        # ===== 5. GRÁFICO DE TENDENCIAS (regresión lineal) =====
        fig5 = plt.figure(figsize=(10, 6))
        ax5 = fig5.add_subplot(111)
        
        if len(df) >= 20:
            # Calcular tendencias (últimos 20 días)
            ventana = min(20, len(df))
            df_tendencia = df.tail(ventana).copy()
            
            # Calcular línea de tendencia
            x = np.arange(len(df_tendencia))
            y = df_tendencia['Close'].values
            
            # Regresión lineal para tendencia
            z = np.polyfit(x, y, 1)
            p = np.poly1d(z)
            
            ax5.plot(df_tendencia.index, y, 'o-', label='Precio', linewidth=2, markersize=4)
            ax5.plot(df_tendencia.index, p(x), 'r--', linewidth=2, label='Tendencia')
            
            # Área de confianza
            std = np.std(y - p(x))
            ax5.fill_between(df_tendencia.index, p(x) - std, p(x) + std, 
                            alpha=0.2, color='red', label='±1 Desv. Est.')
            
            ax5.set_title(f'{nombre_cripto} - Análisis de Tendencia', fontsize=14, fontweight='bold')
            ax5.set_xlabel('Fecha')
            ax5.set_ylabel('Precio ($)')
            ax5.legend()
            ax5.grid(True, alpha=0.3)
            ax5.tick_params(axis='x', rotation=45)
            
            # Formato de eje Y
            ax5.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'${x:,.0f}'))
        else:
            ax5.text(0.5, 0.5, 'Datos insuficientes para análisis de tendencia', 
                    ha='center', va='center', fontsize=12)
            ax5.set_title('Análisis de Tendencia', fontweight='bold')
            ax5.set_xticks([])
            ax5.set_yticks([])
        
        plt.tight_layout()
        
        img_path5 = os.path.join(temp_dir, f'{nombre_cripto}_tendencias.png')
        fig5.savefig(img_path5, dpi=150, bbox_inches='tight')
        imagenes.append(('Análisis de Tendencia', img_path5))
        plt.close(fig5)
        
        # ===== 6. GRÁFICO DE ANÁLISIS TÉCNICO (velas con MA) =====
        fig6 = plt.figure(figsize=(10, 6))
        ax6 = fig6.add_subplot(111)
        
        if 'Open' in df.columns and 'High' in df.columns and 'Low' in df.columns and len(df) > 0:
            # Mostrar últimos 20 días para análisis detallado
            df_analisis = df.tail(min(20, len(df))).copy()
            
            # Crear gráfico de velas simplificado
            for i, (fecha, fila) in enumerate(df_analisis.iterrows()):
                # Línea de alto-bajo
                ax6.plot([i, i], [fila['Low'], fila['High']], color='black', linewidth=1)
                
                # Caja de apertura-cierre
                color = 'green' if fila['Close'] >= fila['Open'] else 'red'
                ax6.plot([i-0.3, i+0.3], [fila['Open'], fila['Open']], color=color, linewidth=3)
                ax6.plot([i-0.3, i+0.3], [fila['Close'], fila['Close']], color=color, linewidth=3)
                
                # Rellenar si es necesario
                if abs(fila['Close'] - fila['Open']) > 0:
                    ax6.fill_between([i-0.3, i+0.3], 
                                    [fila['Open'], fila['Open']], 
                                    [fila['Close'], fila['Close']], 
                                    color=color, alpha=0.3)
            
            # Media móvil de 7 días
            if len(df_analisis) >= 7:
                ma = df_analisis['Close'].rolling(window=7).mean()
                ax6.plot(range(len(df_analisis)), ma, 'b--', linewidth=2, label='MA 7 días')
            
            ax6.set_title(f'{nombre_cripto} - Análisis Técnico (Velas)', fontsize=14, fontweight='bold')
            ax6.set_xlabel('Días')
            ax6.set_ylabel('Precio ($)')
            ax6.set_xticks(range(len(df_analisis)))
            ax6.set_xticklabels([d.strftime('%d/%m') for d in df_analisis.index], rotation=45)
            ax6.legend()
            ax6.grid(True, alpha=0.3)
            
            # Formato de eje Y
            ax6.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'${x:,.0f}'))
        else:
            ax6.text(0.5, 0.5, 'Datos insuficientes para análisis técnico', 
                    ha='center', va='center', fontsize=12)
            ax6.set_title('Análisis Técnico', fontweight='bold')
            ax6.set_xticks([])
            ax6.set_yticks([])
        
        plt.tight_layout()
        
        img_path6 = os.path.join(temp_dir, f'{nombre_cripto}_analisis_tecnico.png')
        fig6.savefig(img_path6, dpi=150, bbox_inches='tight')
        imagenes.append(('Análisis Técnico', img_path6))
        plt.close(fig6)
        
        # ===== 7. FACTORES DE DECISIÓN =====
        fig7 = plt.figure(figsize=(8, 5))
        ax7 = fig7.add_subplot(111)
        
        factores = resultado['decision_info'].get('factores', {})
        if factores:
            nombres = list(factores.keys())
            valores = list(factores.values())
            colores = ['green' if v > 0 else 'red' if v < 0 else 'gray' for v in valores]
            
            bars = ax7.bar(nombres, valores, color=colores, alpha=0.7)
            ax7.set_title(f'Factores de Decisión: {resultado["decision_info"].get("decision", "MANTENER")}', fontweight='bold')
            ax7.set_ylabel('Puntaje')
            ax7.axhline(y=0, color='black', linewidth=0.5)
            
            # Añadir valores en barras
            for bar, valor in zip(bars, valores):
                height = bar.get_height()
                ax7.text(bar.get_x() + bar.get_width()/2, height,
                        f'{valor:+.2f}', ha='center', va='bottom' if height >= 0 else 'top')
        else:
            ax7.text(0.5, 0.5, 'Sin datos de factores', ha='center', va='center')
            ax7.set_title('Factores de Decisión', fontweight='bold')
        
        ax7.grid(True, alpha=0.3, axis='y')
        plt.tight_layout()
        
        img_path7 = os.path.join(temp_dir, f'{nombre_cripto}_factores.png')
        fig7.savefig(img_path7, dpi=150, bbox_inches='tight')
        imagenes.append(('Factores de Decisión', img_path7))
        plt.close(fig7)
        
        print(f"    ✅ Generados {len(imagenes)} gráficos para {nombre_cripto}")
        return imagenes
        
    except Exception as e:
        print(f"    ❌ Error generando gráficos para {nombre_cripto}: {str(e)}")
        import traceback
        traceback.print_exc()
        return []

def generar_pdf_con_todos_los_graficos(resultados, imagenes_por_cripto, archivo_pdf, temp_dir):
    """
    Crea el PDF con TODOS los gráficos incluidos
    """
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from datetime import datetime
        
        # Crear documento
        doc = SimpleDocTemplate(
            archivo_pdf,
            pagesize=A4,
            rightMargin=40,
            leftMargin=40,
            topMargin=40,
            bottomMargin=40
        )
        
        # Obtener estilos
        styles = getSampleStyleSheet()
        
        # Crear estilos personalizados
        styles.add(ParagraphStyle(
            name='Center',
            parent=styles['Normal'],
            alignment=1,  # TA_CENTER
            fontSize=10,
            spaceAfter=6
        ))
        
        styles.add(ParagraphStyle(
            name='CryptoTitle',
            parent=styles['Heading1'],
            fontSize=14,
            spaceAfter=10,
            textColor=colors.HexColor('#2C3E50'),
            spaceBefore=10
        ))
        
        styles.add(ParagraphStyle(
            name='GraphTitle',
            parent=styles['Heading2'],
            fontSize=12,
            spaceAfter=8,
            textColor=colors.HexColor('#34495E'),
            alignment=1  # Centrado
        ))
        
        # Elementos del documento
        elements = []
        
        # ===== PORTADA =====
        elements.append(Paragraph("ANÁLISIS COMPLETO DE CRIPTOMONEDAS", styles['Title']))
        elements.append(Spacer(1, 10))
        elements.append(Paragraph("CON TODOS LOS GRÁFICOS VISUALIZADOS", styles['Heading2']))
        elements.append(Spacer(1, 20))
        elements.append(Paragraph(f"Informe generado: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}", styles['Heading2']))
        elements.append(Paragraph(f"Criptomonedas analizadas: {len(resultados)}", styles['Heading2']))
        elements.append(Spacer(1, 30))
        
        # Estadísticas generales
        decisiones = [r['decision_info']['decision'] for r in resultados]
        compras_fuertes = sum(1 for d in decisiones if 'COMPRAR FUERTE' in d)
        compras = sum(1 for d in decisiones if 'COMPRAR' in d and 'FUERTE' not in d)
        ventas_fuertes = sum(1 for d in decisiones if 'VENDER FUERTE' in d)
        ventas = sum(1 for d in decisiones if 'VENDER' in d and 'FUERTE' not in d)
        mantener = sum(1 for d in decisiones if 'MANTENER' in d)
        
        puntaje_promedio = sum(r['decision_info']['puntaje'] for r in resultados) / len(resultados) if resultados else 0
        confianza_promedio = sum(r['decision_info']['confianza'] for r in resultados) / len(resultados) if resultados else 0
        
        # Resumen ejecutivo
        summary = f"""
        <b>RESUMEN EJECUTIVO</b><br/><br/>
        
        <b>Distribución de decisiones:</b><br/>
        • Compras fuertes: {compras_fuertes}<br/>
        • Compras: {compras}<br/>
        • Ventas: {ventas}<br/>
        • Ventas fuertes: {ventas_fuertes}<br/>
        • Mantener: {mantener}<br/><br/>
        
        <b>Métricas promedio:</b><br/>
        • Puntaje promedio: {puntaje_promedio:+.2f}<br/>
        • Confianza promedio: {confianza_promedio*100:.0f}%<br/>
        • Tendencia general: {'ALCISTA' if puntaje_promedio > 0.1 else 'BAJISTA' if puntaje_promedio < -0.1 else 'NEUTRA'}<br/>
        """
        
        elements.append(Paragraph(summary, styles['Normal']))
        elements.append(Spacer(1, 20))
        
        # ===== TABLA RESUMEN =====
        elements.append(Paragraph("RESUMEN POR CRIPTOMONEDA", styles['Heading1']))
        elements.append(Spacer(1, 10))
        
        # Crear tabla de resumen
        table_data = [['CRIPTO', 'PRECIO', 'TENDENCIA', 'DECISIÓN', 'CONFIANZA', 'CAMBIO %']]
        
        for res in resultados:
            cripto = res['cripto']
            precio = f"${res['precio_actual']:,.2f}"
            tendencia = res['tendencia']
            decision = res['decision_info']['decision']
            confianza = f"{res['decision_info']['confianza']*100:.0f}%"
            cambio = f"{res['prediccion']['cambio_porcentual']:+.1f}%"
            
            table_data.append([cripto, precio, tendencia, decision, confianza, cambio])
        
        # Crear tabla
        table = Table(table_data, colWidths=[1.2*inch, 1.2*inch, 0.8*inch, 1.5*inch, 0.8*inch, 0.8*inch])
        
        # Estilo de tabla
        table_style = TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2E86C1')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.whitesmoke),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
        ])
        
        # Colores según decisión
        for i in range(1, len(table_data)):
            decision = table_data[i][3]
            if 'COMPRAR FUERTE' in decision:
                table_style.add('BACKGROUND', (0, i), (-1, i), colors.HexColor('#D5F4E6'))
            elif 'COMPRAR' in decision:
                table_style.add('BACKGROUND', (0, i), (-1, i), colors.HexColor('#E8F8F5'))
            elif 'VENDER FUERTE' in decision:
                table_style.add('BACKGROUND', (0, i), (-1, i), colors.HexColor('#FADBD8'))
            elif 'VENDER' in decision:
                table_style.add('BACKGROUND', (0, i), (-1, i), colors.HexColor('#FDEDEC'))
            elif 'MANTENER' in decision:
                table_style.add('BACKGROUND', (0, i), (-1, i), colors.HexColor('#FDEBD0'))
        
        table.setStyle(table_style)
        elements.append(table)
        elements.append(PageBreak())
        
        # ===== ANÁLISIS DETALLADO POR CRIPTOMONEDA CON TODOS LOS GRÁFICOS =====
        for i, res in enumerate(resultados, 1):
            cripto = res['cripto']
            
            # Título de la criptomoneda
            elements.append(Paragraph(f"{i}. {cripto}", styles['CryptoTitle']))
            elements.append(Spacer(1, 5))
            
            # Información clave
            info_key = f"""
            <b>Información clave:</b><br/>
            • Precio actual: <b>${res['precio_actual']:,.2f}</b><br/>
            • Tendencia: <b>{res['tendencia']}</b><br/>
            • Decisión: <b>{res['decision_info']['decision']}</b><br/>
            • Confianza: <b>{res['decision_info']['confianza']*100:.0f}%</b><br/>
            • Predicción (24h): <b>${res['prediccion']['prediccion_final']:,.2f}</b><br/>
            • Cambio esperado: <b>{res['prediccion']['cambio_porcentual']:+.1f}%</b><br/>
            • Rango confianza: ${res['prediccion']['intervalo_confianza'][0]:,.2f} - ${res['prediccion']['intervalo_confianza'][1]:,.2f}<br/>
            """
            
            elements.append(Paragraph(info_key, styles['Normal']))
            elements.append(Spacer(1, 5))
            
            # Estadísticas
            stats = f"""
            <b>Estadísticas:</b><br/>
            • Media histórica: ${res['estadisticas']['media']:,.2f}<br/>
            • Mediana: ${res['estadisticas']['mediana']:,.2f}<br/>
            • Mínimo: ${res['estadisticas']['precio_min']:,.2f}<br/>
            • Máximo: ${res['estadisticas']['precio_max']:,.2f}<br/>
            • Volatilidad: {res['estadisticas'].get('desviacion', 0)/max(res['estadisticas'].get('media', 0.0001), 0.0001)*100:.1f}%<br/>
            • Registros analizados: {res['estadisticas']['count_limpio']}<br/>
            """
            
            elements.append(Paragraph(stats, styles['Normal']))
            elements.append(Spacer(1, 10))
            
            # ===== INSERTAR TODOS LOS GRÁFICOS =====
            if cripto in imagenes_por_cripto and imagenes_por_cripto[cripto]:
                elements.append(Paragraph("ANÁLISIS GRÁFICO COMPLETO", styles['Heading2']))
                elements.append(Spacer(1, 10))
                
                # Insertar imágenes
                for graph_name, img_path in imagenes_por_cripto[cripto]:
                    if os.path.exists(img_path):
                        try:
                            # Título del gráfico
                            elements.append(Paragraph(graph_name, styles['GraphTitle']))
                            
                            # Imagen del gráfico
                            img = Image(img_path, width=6.5*inch, height=4.5*inch)
                            elements.append(img)
                            elements.append(Spacer(1, 5))
                            
                            # Si son muchos gráficos, hacer salto de página después de cada 2
                            if len(imagenes_por_cripto[cripto]) > 4 and (imagenes_por_cripto[cripto].index((graph_name, img_path)) + 1) % 2 == 0:
                                elements.append(PageBreak())
                                # Volver a poner título si no es el último
                                if imagenes_por_cripto[cripto].index((graph_name, img_path)) < len(imagenes_por_cripto[cripto]) - 1:
                                    elements.append(Paragraph(f"{i}. {cripto} (continuación)", styles['CryptoTitle']))
                                    elements.append(Spacer(1, 5))
                        except Exception as e:
                            print(f"    ⚠️ Error insertando gráfico {graph_name}: {str(e)}")
                            continue
            
            # Razones para la decisión
            razones = res['decision_info'].get('razones', [])
            if razones:
                elements.append(Spacer(1, 10))
                razones_text = "<b>Razones para la decisión:</b><br/>• " + "<br/>• ".join(razones)
                elements.append(Paragraph(razones_text, styles['Normal']))
            
            # Salto de página después de cada criptomoneda (excepto la última)
            if i < len(resultados):
                elements.append(PageBreak())
            else:
                elements.append(Spacer(1, 20))
        
        # ===== RECOMENDACIONES FINALES =====
        elements.append(PageBreak())
        elements.append(Paragraph("RECOMENDACIONES FINALES", styles['Heading1']))
        elements.append(Spacer(1, 20))
        
        # Mejores oportunidades
        mejores_compras = [r for r in resultados if 'COMPRAR' in r['decision_info']['decision']]
        mejores_ventas = [r for r in resultados if 'VENDER' in r['decision_info']['decision']]
        
        if mejores_compras:
            elements.append(Paragraph("📈 MEJORES OPCIONES DE COMPRA:", styles['Heading2']))
            elements.append(Spacer(1, 10))
            
            for r in sorted(mejores_compras, key=lambda x: x['decision_info']['puntaje'], reverse=True)[:3]:
                elements.append(Paragraph(f"• {r['cripto']}: ${r['precio_actual']:,.2f} (Confianza: {r['decision_info']['confianza']*100:.0f}%)", styles['Normal']))
            
            elements.append(Spacer(1, 10))
        
        if mejores_ventas:
            elements.append(Paragraph("📉 MEJORES OPCIONES DE VENTA:", styles['Heading2']))
            elements.append(Spacer(1, 10))
            
            for r in sorted(mejores_ventas, key=lambda x: x['decision_info']['puntaje'])[:3]:
                elements.append(Paragraph(f"• {r['cripto']}: ${r['precio_actual']:,.2f} (Confianza: {r['decision_info']['confianza']*100:.0f}%)", styles['Normal']))
            
            elements.append(Spacer(1, 10))
        
        if not mejores_compras and not mejores_ventas:
            elements.append(Paragraph("⚪ No hay oportunidades claras de compra/venta", styles['Normal']))
            elements.append(Spacer(1, 10))
        
        # ===== ADVERTENCIA =====
        elements.append(Spacer(1, 20))
        warning = """
        <b>⚠️ ADVERTENCIA IMPORTANTE</b><br/><br/>
        
        Este análisis es puramente informativo y no constituye asesoramiento financiero.<br/>
        Las criptomonedas son activos de alta volatilidad y conllevan riesgos significativos.<br/>
        Invierta bajo su propio riesgo y consulte con un asesor financiero certificado.<br/><br/>
        
        Los datos históricos no garantizan resultados futuros.<br/>
        Diversifique su inversión y no invierta más de lo que pueda permitirse perder.
        """
        
        elements.append(Paragraph(warning, styles['Normal']))
        elements.append(Spacer(1, 10))
        elements.append(Paragraph(f"Documento generado el: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}", styles['Italic']))
        
        # ===== CONSTRUIR PDF =====
        print("🔄 Construyendo documento PDF con TODOS los gráficos...")
        doc.build(elements)
        
        # Verificar que el archivo se creó
        import os
        if os.path.exists(archivo_pdf):
            file_size = os.path.getsize(archivo_pdf)
            print(f"✅ PDF con TODOS los gráficos creado exitosamente: {archivo_pdf} ({file_size} bytes)")
            return archivo_pdf
        else:
            print(f"❌ Error: Archivo PDF no creado: {archivo_pdf}")
            return None
            
    except Exception as e:
        print(f"❌ Error en generar_pdf_con_todos_los_graficos: {str(e)}")
        import traceback
        traceback.print_exc()
        return None

# Las funciones exportar_a_pdf_sin_graficos, exportar_a_csv, exportar_a_json y generar_txt_como_alternativa 
# se mantienen igual que en tu código original para compatibilidad

def exportar_a_pdf_sin_graficos(resultados: list, archivo_pdf: str = None):
    """
    Exporta resultados a un archivo PDF sin gráficos (versión básica)
    Esta es la función original que mantiene la compatibilidad
    """
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
        from reportlab.lib.styles import getSampleStyleSheet
        from datetime import datetime
        
        # Filtrar solo resultados exitosos
        resultados_exitosos = [r for r in resultados if r.get('success', False)]
        
        if not resultados_exitosos:
            print("❌ No hay resultados exitosos para exportar")
            return None
        
        # Si no se especifica archivo, crear uno por defecto
        if archivo_pdf is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            archivo_pdf = f"resultados/analisis_criptomonedas_{timestamp}.pdf"
        
        # Crear documento
        doc = SimpleDocTemplate(
            archivo_pdf,
            pagesize=A4,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=72
        )
        
        # Obtener estilos
        styles = getSampleStyleSheet()
        
        # Elementos del documento
        elements = []
        
        # ===== PORTADA =====
        elements.append(Paragraph("INFORME DE ANÁLISIS", styles['Title']))
        elements.append(Paragraph("DE CRIPTOMONEDAS", styles['Title']))
        elements.append(Spacer(1, 20))
        elements.append(Paragraph(f"Fecha: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}", styles['Heading2']))
        elements.append(Paragraph(f"Criptomonedas analizadas: {len(resultados_exitosos)}", styles['Heading2']))
        elements.append(Spacer(1, 30))
        
        # Estadísticas generales
        decisiones = [r['decision_info']['decision'] for r in resultados_exitosos]
        compras = sum(1 for d in decisiones if 'COMPRAR' in d)
        ventas = sum(1 for d in decisiones if 'VENDER' in d)
        mantener = sum(1 for d in decisiones if 'MANTENER' in d)
        
        # Resumen
        summary_text = f"""
        RESUMEN GENERAL
        
        • Total criptomonedas analizadas: {len(resultados_exitosos)}
        • Recomendaciones de COMPRA: {compras}
        • Recomendaciones de VENTA: {ventas}
        • Recomendaciones de MANTENER: {mantener}
        
        Fecha de generación: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}
        """
        
        elements.append(Paragraph("RESUMEN EJECUTIVO", styles['Heading1']))
        elements.append(Spacer(1, 10))
        elements.append(Paragraph(summary_text, styles['Normal']))
        elements.append(Spacer(1, 20))
        
        # ===== TABLA DE RESULTADOS =====
        elements.append(Paragraph("RESULTADOS DETALLADOS", styles['Heading1']))
        elements.append(Spacer(1, 10))
        
        # Crear datos para la tabla
        table_data = [['CRIPTO', 'PRECIO', 'TENDENCIA', 'DECISIÓN', 'CONFIANZA', 'CAMBIO %']]
        
        for res in resultados_exitosos:
            cripto = res['cripto']
            precio = f"${res['precio_actual']:,.2f}"
            tendencia = res['tendencia']
            decision = res['decision_info']['decision']
            confianza = f"{res['decision_info']['confianza']*100:.0f}%"
            cambio = f"{res['prediccion']['cambio_porcentual']:+.1f}%"
            
            table_data.append([cripto, precio, tendencia, decision, confianza, cambio])
        
        # Crear tabla
        table = Table(table_data, colWidths=[1.2*72, 1.2*72, 0.8*72, 1.5*72, 0.8*72, 0.8*72])
        
        # Estilo de tabla
        table_style = TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2E86C1')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.whitesmoke),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
        ])
        
        # Añadir colores según decisión
        for i in range(1, len(table_data)):
            decision = table_data[i][3]
            if 'COMPRAR' in decision:
                table_style.add('BACKGROUND', (0, i), (-1, i), colors.HexColor('#D5F4E6'))
            elif 'VENDER' in decision:
                table_style.add('BACKGROUND', (0, i), (-1, i), colors.HexColor('#FADBD8'))
            elif 'MANTENER' in decision:
                table_style.add('BACKGROUND', (0, i), (-1, i), colors.HexColor('#FDEBD0'))
        
        table.setStyle(table_style)
        elements.append(table)
        elements.append(Spacer(1, 20))
        
        # ===== DETALLES POR CRIPTOMONEDA =====
        elements.append(PageBreak())
        elements.append(Paragraph("ANÁLISIS INDIVIDUAL", styles['Heading1']))
        elements.append(Spacer(1, 10))
        
        for i, res in enumerate(resultados_exitosos, 1):
            elements.append(Paragraph(f"{i}. {res['cripto']}", styles['Heading2']))
            elements.append(Spacer(1, 5))
            
            # Información detallada
            detalles = f"""
            Precio actual: ${res['precio_actual']:,.2f}
            Tendencia: {res['tendencia']}
            Decisión: {res['decision_info']['decision']}
            Confianza: {res['decision_info']['confianza']*100:.0f}%
            Predicción (24h): ${res['prediccion']['prediccion_final']:,.2f}
            Cambio esperado: {res['prediccion']['cambio_porcentual']:+.1f}%
            Media histórica: ${res['estadisticas']['media']:,.2f}
            Mínimo: ${res['estadisticas']['precio_min']:,.2f}
            Máximo: ${res['estadisticas']['precio_max']:,.2f}
            Registros analizados: {res['estadisticas']['count_limpio']}
            """
            
            elements.append(Paragraph(detalles, styles['Normal']))
            elements.append(Spacer(1, 15))
            
            # Insertar salto de página cada 3 criptomonedas
            if i % 3 == 0 and i < len(resultados_exitosos):
                elements.append(PageBreak())
        
        # ===== ADVERTENCIA =====
        elements.append(PageBreak())
        elements.append(Paragraph("ADVERTENCIA IMPORTANTE", styles['Heading1']))
        elements.append(Spacer(1, 10))
        
        warning = """
        Este análisis es puramente informativo y no constituye asesoramiento financiero.
        
        Las criptomonedas son activos de alta volatilidad y conllevan riesgos significativos.
        Invierta bajo su propio riesgo y consulte con un asesor financiero certificado.
        """
        
        elements.append(Paragraph(warning, styles['Normal']))
        elements.append(Spacer(1, 20))
        elements.append(Paragraph(f"Documento generado el: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}", styles['Italic']))
        
        # Construir el PDF
        print("🔄 Construyendo documento PDF...")
        doc.build(elements)
        
        # Verificar que el archivo se creó
        import os
        if os.path.exists(archivo_pdf):
            file_size = os.path.getsize(archivo_pdf)
            print(f"✅ PDF creado exitosamente: {archivo_pdf} ({file_size} bytes)")
            return archivo_pdf
        else:
            print(f"❌ Error: Archivo PDF no creado: {archivo_pdf}")
            return None
            
    except Exception as e:
        print(f"❌ Error en exportar_a_pdf_sin_graficos: {str(e)}")
        import traceback
        traceback.print_exc()
        return None

def exportar_a_csv(resultados: list, archivo_csv: str) -> str:
    """
    Exporta resultados a archivo CSV
    """
    try:
        import csv
        from datetime import datetime
        
        # Crear directorio si no existe
        import os
        os.makedirs(os.path.dirname(archivo_csv) if os.path.dirname(archivo_csv) else '.', exist_ok=True)
        
        with open(archivo_csv, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.writer(f, delimiter=',')
            
            # Encabezado
            writer.writerow([
                'CRIPTOMONEDA', 'FECHA_ANALISIS', 'PRECIO_ACTUAL', 'TENDENCIA',
                'MEDIA', 'MEDIANA', 'MINIMO', 'MAXIMO', 'VOLATILIDAD_PCT',
                'PREDICCION_24H', 'CAMBIO_PORCENTUAL', 'INTERVALO_MIN', 'INTERVALO_MAX',
                'DECISION', 'CONFIANZA_PCT', 'PUNTAJE', 'REGISTROS_ANALIZADOS'
            ])
            
            # Datos
            for res in resultados:
                if not res.get('success', False):
                    continue
                
                writer.writerow([
                    res.get('cripto', 'N/A'),
                    res.get('fecha_analisis', datetime.now()).strftime('%Y-%m-%d %H:%M:%S'),
                    f"{res.get('precio_actual', 0):.4f}",
                    res.get('tendencia', 'N/A'),
                    f"{res.get('estadisticas', {}).get('media', 0):.4f}",
                    f"{res.get('estadisticas', {}).get('mediana', 0):.4f}",
                    f"{res.get('estadisticas', {}).get('precio_min', 0):.4f}",
                    f"{res.get('estadisticas', {}).get('precio_max', 0):.4f}",
                    f"{res.get('estadisticas', {}).get('desviacion', 0)/max(res.get('estadisticas', {}).get('media', 0.0001), 0.0001)*100:.2f}",
                    f"{res.get('prediccion', {}).get('prediccion_final', 0):.4f}",
                    f"{res.get('prediccion', {}).get('cambio_porcentual', 0):.2f}",
                    f"{res.get('prediccion', {}).get('intervalo_confianza', (0, 0))[0]:.4f}",
                    f"{res.get('prediccion', {}).get('intervalo_confianza', (0, 0))[1]:.4f}",
                    res.get('decision_info', {}).get('decision', 'MANTENER'),
                    f"{res.get('decision_info', {}).get('confianza', 0.5)*100:.1f}",
                    f"{res.get('decision_info', {}).get('puntaje', 0):.3f}",
                    res.get('estadisticas', {}).get('count_limpio', 0)
                ])
        
        print(f"✅ CSV exportado exitosamente: {archivo_csv}")
        return archivo_csv
        
    except Exception as e:
        print(f"❌ Error exportando CSV: {str(e)}")
        import traceback
        traceback.print_exc()
        return None

def exportar_a_json(resultados: list, archivo_json: str) -> str:
    """
    Exporta resultados a archivo JSON
    """
    try:
        import json
        from datetime import datetime
        
        # Crear directorio si no existe
        import os
        os.makedirs(os.path.dirname(archivo_json) if os.path.dirname(archivo_json) else '.', exist_ok=True)
        
        # Convertir a formato serializable
        resultados_serializable = []
        
        for res in resultados:
            if not res.get('success', False):
                continue
            
            res_copy = res.copy()
            
            # Convertir fecha a string
            if 'fecha_analisis' in res_copy and isinstance(res_copy['fecha_analisis'], datetime):
                res_copy['fecha_analisis'] = res_copy['fecha_analisis'].isoformat()
            
            # Eliminar dataframe (no serializable)
            if 'dataframe' in res_copy:
                del res_copy['dataframe']
            
            # Asegurar que todos los valores sean serializables
            for key, value in list(res_copy.items()):
                if isinstance(value, (np.float32, np.float64)):
                    res_copy[key] = float(value)
                elif isinstance(value, (np.int32, np.int64)):
                    res_copy[key] = int(value)
                elif isinstance(value, np.ndarray):
                    res_copy[key] = value.tolist()
                elif isinstance(value, pd.Timestamp):
                    res_copy[key] = value.isoformat()
            
            resultados_serializable.append(res_copy)
        
        # Escribir JSON
        with open(archivo_json, 'w', encoding='utf-8') as f:
            json.dump(resultados_serializable, f, indent=2, ensure_ascii=False, default=str)
        
        print(f"✅ JSON exportado exitosamente: {archivo_json}")
        return archivo_json
        
    except Exception as e:
        print(f"❌ Error exportando JSON: {str(e)}")
        import traceback
        traceback.print_exc()
        return None

def generar_txt_como_alternativa(resultados: list, archivo_txt: str) -> str:
    """
    Genera un archivo TXT como alternativa cuando no se puede generar PDF
    """
    try:
        import os
        from datetime import datetime
        
        # Crear directorio si no existe
        os.makedirs(os.path.dirname(archivo_txt) if os.path.dirname(archivo_txt) else '.', exist_ok=True)
        
        with open(archivo_txt, 'w', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write("INFORME DE ANÁLISIS DE CRIPTOMONEDAS\n".center(80))
            f.write("=" * 80 + "\n\n")
            
            f.write(f"Fecha de generación: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n")
            f.write(f"Criptomonedas analizadas: {len([r for r in resultados if r.get('success', False)])}\n\n")
            
            f.write("-" * 80 + "\n")
            f.write("RESUMEN POR CRIPTOMONEDA\n")
            f.write("-" * 80 + "\n\n")
            
            # Tabla de resumen
            f.write(f"{'CRIPTO':<15} {'PRECIO':>12} {'TENDENCIA':>12} {'DECISIÓN':<20} {'CONFIANZA':>10} {'CAMBIO %':>10}\n")
            f.write("-" * 80 + "\n")
            
            for res in resultados:
                if not res.get('success', False):
                    continue
                
                cripto = res.get('cripto', 'N/A')
                precio = f"${res.get('precio_actual', 0):,.2f}"
                tendencia = res.get('tendencia', 'N/A')
                decision = res.get('decision_info', {}).get('decision', 'MANTENER')
                confianza = f"{res.get('decision_info', {}).get('confianza', 0.5)*100:.0f}%"
                cambio = f"{res.get('prediccion', {}).get('cambio_porcentual', 0):+.1f}%"
                
                f.write(f"{cripto:<15} {precio:>12} {tendencia:>12} {decision:<20} {confianza:>10} {cambio:>10}\n")
            
            f.write("\n" + "-" * 80 + "\n")
            f.write("DETALLES POR CRIPTOMONEDA\n")
            f.write("-" * 80 + "\n\n")
            
            # Detalles por criptomoneda
            for i, res in enumerate([r for r in resultados if r.get('success', False)], 1):
                f.write(f"{i}. {res['cripto']}\n")
                f.write(f"   Precio actual: ${res['precio_actual']:,.2f}\n")
                f.write(f"   Tendencia: {res['tendencia']}\n")
                f.write(f"   Decisión: {res['decision_info']['decision']}\n")
                f.write(f"   Confianza: {res['decision_info']['confianza']*100:.0f}%\n")
                f.write(f"   Predicción (24h): ${res['prediccion']['prediccion_final']:,.2f}\n")
                f.write(f"   Cambio esperado: {res['prediccion']['cambio_porcentual']:+.1f}%\n")
                f.write(f"   Rango confianza: ${res['prediccion']['intervalo_confianza'][0]:,.2f} - ${res['prediccion']['intervalo_confianza'][1]:,.2f}\n")
                f.write(f"   Media histórica: ${res['estadisticas']['media']:,.2f}\n")
                f.write(f"   Mínimo: ${res['estadisticas']['precio_min']:,.2f}\n")
                f.write(f"   Máximo: ${res['estadisticas']['precio_max']:,.2f}\n")
                f.write(f"   Registros analizados: {res['estadisticas']['count_limpio']}\n")
                
                razones = res['decision_info'].get('razones', [])
                if razones:
                    f.write(f"   Razones: {', '.join(razones)}\n")
                
                f.write("\n")
            
            # Advertencia
            f.write("=" * 80 + "\n")
            f.write("ADVERTENCIA IMPORTANTE\n")
            f.write("=" * 80 + "\n\n")
            f.write("Este análisis es puramente informativo y no constituye asesoramiento financiero.\n")
            f.write("Las criptomonedas son activos de alta volatilidad y conllevan riesgos significativos.\n")
            f.write("Invierta bajo su propio riesgo y consulte con un asesor financiero certificado.\n\n")
            f.write(f"Documento generado el: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n")
        
        print(f"✅ TXT generado como alternativa: {archivo_txt}")
        return archivo_txt
        
    except Exception as e:
        print(f"❌ Error generando TXT: {str(e)}")
        import traceback
        traceback.print_exc()
        return None