# main.py - Versión consola del analizador de criptomonedas

from functions import *
import os
import sys

def main_menu():
    """Menú principal de la versión consola"""
    print("\n" + "="*60)
    print("SISTEMA DE ANÁLISIS DE CRIPTOMONEDAS - VERSIÓN CONSOLA")
    print("="*60)
    
    while True:
        print("\n📊 MENÚ PRINCIPAL:")
        print("1. 📈 Analizar criptomonedas disponibles")
        print("2. 🔍 Analizar criptomoneda específica")
        print("3. 📁 Listar criptomonedas disponibles")
        print("4. 💾 Exportar resultados anteriores")
        print("5. 📊 Mostrar gráficos")
        print("6. 🚪 Salir")
        
        opcion = input("\nSeleccione una opción (1-6): ").strip()
        
        if opcion == "1":
            analizar_criptomonedas()
        elif opcion == "2":
            analizar_cripto_especifica()
        elif opcion == "3":
            listar_criptomonedas()
        elif opcion == "4":
            exportar_resultados_menu()
        elif opcion == "5":
            mostrar_graficos_menu()
        elif opcion == "6":
            print("\n👋 ¡Hasta pronto!")
            break
        else:
            print("❌ Opción inválida. Intente nuevamente.")

def analizar_criptomonedas():
    """Analizar todas las criptomonedas disponibles"""
    print("\n📊 ANALIZANDO CRIPTOMONEDAS DISPONIBLES...")
    
    # Listar criptomonedas disponibles
    criptos = listar_criptomonedas_disponibles("data")
    
    if not criptos:
        print("❌ No hay criptomonedas disponibles para analizar.")
        return
    
    print(f"\n🔍 Encontradas {len(criptos)} criptomonedas:")
    for i, cripto in enumerate(criptos, 1):
        print(f"   {i}. {cripto}")
    
    # Preguntar cuáles analizar
    print("\n¿Analizar todas las criptomonedas? (s/n): ", end="")
    if input().strip().lower() == 's':
        criptos_a_analizar = criptos
    else:
        print("\nSeleccione las criptomonedas a analizar (ej: 1,3,5 o 'all' para todas):")
        seleccion = input("Selección: ").strip()
        
        if seleccion.lower() == 'all':
            criptos_a_analizar = criptos
        else:
            try:
                indices = [int(i.strip()) for i in seleccion.split(',')]
                criptos_a_analizar = [criptos[i-1] for i in indices if 1 <= i <= len(criptos)]
            except:
                print("❌ Selección inválida. Analizando todas.")
                criptos_a_analizar = criptos
    
    if not criptos_a_analizar:
        print("❌ No se seleccionaron criptomonedas para analizar.")
        return
    
    # Realizar análisis
    resultados = analisis_lote_criptos(criptos_a_analizar, "data", mostrar_resumen=True)
    
    # Preguntar si exportar resultados
    print("\n💾 ¿Exportar resultados? (s/n): ", end="")
    if input().strip().lower() == 's':
        exportar_resultados_interactivo(resultados)

def analizar_cripto_especifica():
    """Analizar una criptomoneda específica"""
    print("\n🔍 ANALIZAR CRIPTOMONEDA ESPECÍFICA")
    
    criptos = listar_criptomonedas_disponibles("data")
    
    if not criptos:
        print("❌ No hay criptomonedas disponibles.")
        return
    
    print("\nCriptomonedas disponibles:")
    for i, cripto in enumerate(criptos, 1):
        print(f"   {i}. {cripto}")
    
    try:
        seleccion = int(input(f"\nSeleccione una criptomoneda (1-{len(criptos)}): ").strip())
        if 1 <= seleccion <= len(criptos):
            cripto_seleccionada = criptos[seleccion-1]
            
            print(f"\n📊 Analizando {cripto_seleccionada}...")
            resultado = analisis_rapido_cripto(cripto_seleccionada, "data")
            
            if resultado.get('success'):
                mostrar_resultado_individual(resultado)
                
                # Preguntar si mostrar gráfico
                print("\n📈 ¿Mostrar gráfico detallado? (s/n): ", end="")
                if input().strip().lower() == 's':
                    try:
                        visualizacion_completa(
                            resultado['dataframe'],
                            resultado['cripto'],
                            resultado['estadisticas'],
                            resultado['prediccion'],
                            resultado['decision_info'],
                            resultado['tendencia']
                        )
                    except Exception as e:
                        print(f"❌ Error al mostrar gráfico: {str(e)}")
            else:
                print(f"❌ Error analizando {cripto_seleccionada}: {resultado.get('error', 'Desconocido')}")
        else:
            print("❌ Selección fuera de rango.")
    except ValueError:
        print("❌ Entrada inválida. Debe ser un número.")

def listar_criptomonedas():
    """Listar todas las criptomonedas disponibles"""
    print("\n📋 LISTADO DE CRIPTOMONEDAS DISPONIBLES")
    print("="*50)
    
    criptos = listar_criptomonedas_disponibles("data")
    
    if not criptos:
        print("No hay criptomonedas disponibles en la carpeta 'data/'")
        print("\n📝 Puede crear archivos CSV manualmente o usar la GUI para subirlos.")
        return
    
    print(f"\nTotal: {len(criptos)} criptomonedas encontradas\n")
    
    for i, cripto in enumerate(criptos, 1):
        # Verificar si el archivo existe y obtener información básica
        archivo = os.path.join("data", f"{cripto}.csv")
        if os.path.exists(archivo):
            try:
                df = pd.read_csv(archivo, nrows=1)
                tamaño = os.path.getsize(archivo)
                print(f"{i:2d}. {cripto:15} 📁 {tamaño/1024:.1f} KB")
            except:
                print(f"{i:2d}. {cripto:15} 📁 (error al leer)")
        else:
            print(f"{i:2d}. {cripto:15} ❌ No encontrado")

def exportar_resultados_menu():
    """Menú para exportar resultados"""
    print("\n💾 EXPORTAR RESULTADOS")
    
    # Verificar si hay archivos de resultados previos
    if not os.path.exists("resultados"):
        print("❌ No hay resultados previos para exportar.")
        print("   Realice un análisis primero.")
        return
    
    # Listar archivos de resultados
    archivos = [f for f in os.listdir("resultados") if f.startswith("analisis_")]
    
    if not archivos:
        print("❌ No hay archivos de resultados previos.")
        return
    
    print(f"\nArchivos de resultados encontrados ({len(archivos)}):")
    for i, archivo in enumerate(sorted(archivos, reverse=True)[:10], 1):  # Mostrar solo los 10 más recientes
        print(f"   {i}. {archivo}")
    
    print("\nLos resultados se guardan automáticamente después de cada análisis.")
    print("Puede encontrar los archivos en la carpeta 'resultados/'")

def mostrar_graficos_menu():
    """Menú para mostrar gráficos"""
    print("\n📊 MOSTRAR GRÁFICOS")
    
    criptos = listar_criptomonedas_disponibles("data")
    
    if not criptos:
        print("❌ No hay criptomonedas disponibles.")
        return
    
    print("\nSeleccione una criptomoneda para ver gráficos:")
    for i, cripto in enumerate(criptos, 1):
        print(f"   {i}. {cripto}")
    
    try:
        seleccion = int(input(f"\nSelección (1-{len(criptos)}): ").strip())
        if 1 <= seleccion <= len(criptos):
            cripto_seleccionada = criptos[seleccion-1]
            
            # Cargar datos
            df = importar_base_cripto(cripto_seleccionada, "data")
            
            if df.empty:
                print(f"❌ No se pudieron cargar datos para {cripto_seleccionada}")
                return
            
            # Mostrar menú de tipos de gráfico
            print("\n📈 TIPOS DE GRÁFICO:")
            print("   1. Precio histórico con medias móviles")
            print("   2. Gráfico de velas (últimos 20 días)")
            print("   3. Volumen de transacciones")
            print("   4. Distribución de precios")
            print("   5. Análisis completo (múltiples gráficos)")
            
            tipo = input("\nSeleccione tipo de gráfico (1-5): ").strip()
            
            if tipo == "1":
                mostrar_grafico_precio_historico(df, cripto_seleccionada)
            elif tipo == "2":
                mostrar_grafico_velas(df, cripto_seleccionada)
            elif tipo == "3":
                mostrar_grafico_volumen(df, cripto_seleccionada)
            elif tipo == "4":
                mostrar_grafico_distribucion(df, cripto_seleccionada)
            elif tipo == "5":
                # Para análisis completo necesitamos todos los datos
                resultado = analisis_rapido_cripto(cripto_seleccionada, "data")
                if resultado.get('success'):
                    visualizacion_completa(
                        resultado['dataframe'],
                        resultado['cripto'],
                        resultado['estadisticas'],
                        resultado['prediccion'],
                        resultado['decision_info'],
                        resultado['tendencia']
                    )
                else:
                    print(f"❌ Error: {resultado.get('error', 'Desconocido')}")
            else:
                print("❌ Opción inválida.")
        else:
            print("❌ Selección fuera de rango.")
    except ValueError:
        print("❌ Entrada inválida.")

def mostrar_grafico_precio_historico(df, nombre_cripto):
    """Mostrar gráfico de precio histórico"""
    plt.figure(figsize=(12, 6))
    plt.plot(df.index, df['Close'], label='Precio de Cierre', linewidth=2)
    
    # Añadir medias móviles
    for periodo, color in [(7, 'orange'), (14, 'green'), (30, 'red')]:
        if len(df) >= periodo:
            ma = df['Close'].rolling(window=periodo).mean()
            plt.plot(df.index, ma, label=f'MA{periodo}', linestyle='--', color=color)
    
    plt.title(f'{nombre_cripto} - Precio Histórico', fontsize=14, fontweight='bold')
    plt.xlabel('Fecha')
    plt.ylabel('Precio ($)')
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.show()

def mostrar_grafico_velas(df, nombre_cripto):
    """Mostrar gráfico de velas simplificado"""
    # Tomar últimos 20 días
    df_reciente = df.tail(min(20, len(df))).copy()
    
    fig, ax = plt.subplots(figsize=(12, 6))
    
    for i, (fecha, fila) in enumerate(df_reciente.iterrows()):
        # Línea de alto-bajo
        ax.plot([i, i], [fila['Low'], fila['High']], color='black', linewidth=1)
        
        # Caja de apertura-cierre
        color = 'green' if fila['Close'] >= fila['Open'] else 'red'
        ax.plot([i-0.3, i+0.3], [fila['Open'], fila['Open']], color=color, linewidth=3)
        ax.plot([i-0.3, i+0.3], [fila['Close'], fila['Close']], color=color, linewidth=3)
        
        # Rellenar
        if abs(fila['Close'] - fila['Open']) > 0:
            ax.fill_between([i-0.3, i+0.3], 
                           [fila['Open'], fila['Open']], 
                           [fila['Close'], fila['Close']], 
                           color=color, alpha=0.3)
    
    ax.set_title(f'{nombre_cripto} - Gráfico de Velas (Últimos {len(df_reciente)} días)', 
                fontsize=14, fontweight='bold')
    ax.set_xlabel('Días')
    ax.set_ylabel('Precio ($)')
    ax.set_xticks(range(len(df_reciente)))
    ax.set_xticklabels([d.strftime('%d/%m') for d in df_reciente.index], rotation=45)
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.show()

def mostrar_grafico_volumen(df, nombre_cripto):
    """Mostrar gráfico de volumen"""
    df_reciente = df.tail(min(30, len(df))).copy()
    
    fig, ax1 = plt.subplots(figsize=(12, 6))
    
    # Barras de volumen
    ax1.bar(df_reciente.index, df_reciente['Volume'], alpha=0.7, color='blue', label='Volumen')
    ax1.set_xlabel('Fecha')
    ax1.set_ylabel('Volumen', color='blue')
    ax1.tick_params(axis='y', labelcolor='blue')
    
    # Precio en segundo eje
    ax2 = ax1.twinx()
    ax2.plot(df_reciente.index, df_reciente['Close'], 'r-', linewidth=2, label='Precio')
    ax2.set_ylabel('Precio ($)', color='red')
    ax2.tick_params(axis='y', labelcolor='red')
    
    plt.title(f'{nombre_cripto} - Volumen de Transacciones', fontsize=14, fontweight='bold')
    ax1.tick_params(axis='x', rotation=45)
    ax1.grid(True, alpha=0.3, axis='x')
    
    # Combinar leyendas
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc='upper left')
    
    plt.tight_layout()
    plt.show()

def mostrar_grafico_distribucion(df, nombre_cripto):
    """Mostrar histograma de distribución de precios"""
    plt.figure(figsize=(10, 6))
    plt.hist(df['Close'].dropna(), bins=20, alpha=0.7, color='skyblue', edgecolor='black')
    
    precio_actual = df['Close'].iloc[-1] if len(df) > 0 else 0
    media = df['Close'].mean()
    
    plt.axvline(x=precio_actual, color='red', linestyle='--', linewidth=2, 
                label=f'Actual: ${precio_actual:,.2f}')
    plt.axvline(x=media, color='green', linestyle='--', linewidth=2, 
                label=f'Media: ${media:,.2f}')
    
    plt.title(f'{nombre_cripto} - Distribución de Precios', fontsize=14, fontweight='bold')
    plt.xlabel('Precio ($)')
    plt.ylabel('Frecuencia')
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.show()

def mostrar_resultado_individual(resultado):
    """Mostrar resultado individual en consola"""
    print("\n" + "="*60)
    print(f"RESULTADO - {resultado['cripto']}")
    print("="*60)
    
    print(f"📅 Fecha análisis: {resultado['fecha_analisis'].strftime('%d/%m/%Y %H:%M')}")
    print(f"💰 Precio actual: ${resultado['precio_actual']:,.2f}")
    print(f"📊 Tendencia: {resultado['tendencia']}")
    
    print(f"\n📈 PREDICCIÓN:")
    print(f"   • Para mañana: ${resultado['prediccion']['prediccion_final']:,.2f}")
    print(f"   • Cambio esperado: {resultado['prediccion']['cambio_porcentual']:+.1f}%")
    print(f"   • Intervalo confianza: ${resultado['prediccion']['intervalo_confianza'][0]:,.2f} - ${resultado['prediccion']['intervalo_confianza'][1]:,.2f}")
    
    print(f"\n⚡ DECISIÓN: {resultado['decision_info']['decision']}")
    print(f"   • Confianza: {resultado['decision_info']['confianza']*100:.0f}%")
    print(f"   • Puntaje: {resultado['decision_info']['puntaje']:+.2f}")
    
    if resultado['decision_info'].get('razones'):
        print(f"   • Razones: {', '.join(resultado['decision_info']['razones'])}")
    
    print(f"\n📊 ESTADÍSTICAS:")
    print(f"   • Media: ${resultado['estadisticas']['media']:,.2f}")
    print(f"   • Mediana: ${resultado['estadisticas']['mediana']:,.2f}")
    print(f"   • Mínimo: ${resultado['estadisticas']['precio_min']:,.2f}")
    print(f"   • Máximo: ${resultado['estadisticas']['precio_max']:,.2f}")
    print(f"   • Volatilidad: {resultado['estadisticas']['desviacion']/max(resultado['estadisticas']['media'], 0.0001)*100:.1f}%")
    
    print(f"\n📋 DATOS:")
    print(f"   • Registros analizados: {resultado['estadisticas']['count_limpio']}")
    print(f"   • Periodo: {resultado['dataframe'].index.min().strftime('%d/%m/%Y')} - {resultado['dataframe'].index.max().strftime('%d/%m/%Y')}")

def exportar_resultados_interactivo(resultados):
    """Exportar resultados de forma interactiva"""
    print("\n💾 EXPORTAR RESULTADOS")
    print("1. 📄 Exportar a CSV")
    print("2. 📊 Exportar a JSON")
    print("3. 📑 Exportar a PDF (si está disponible)")
    print("4. ❌ Cancelar")
    
    opcion = input("\nSeleccione formato (1-4): ").strip()
    
    if opcion == "1":
        archivo = exportar_resultados(resultados, 'csv')
        if archivo:
            print(f"✅ Resultados exportados a: {archivo}")
    elif opcion == "2":
        archivo = exportar_resultados(resultados, 'json')
        if archivo:
            print(f"✅ Resultados exportados a: {archivo}")
    elif opcion == "3":
        archivo = exportar_a_pdf(resultados)
        if archivo:
            print(f"✅ Resultados exportados a: {archivo}")
    elif opcion == "4":
        print("❌ Exportación cancelada.")
    else:
        print("❌ Opción inválida.")

def main():
    """Función principal"""
    print("\n" + "="*60)
    print("BIENVENIDO AL SISTEMA DE ANÁLISIS DE CRIPTOMONEDAS")
    print("="*60)
    print("Versión: Consola")
    print("Carpeta de datos: data/")
    print("="*60)
    
    # Verificar carpeta de datos
    if not os.path.exists("data"):
        print("\n📁 Creando carpeta 'data/'...")
        os.makedirs("data", exist_ok=True)
        print("✅ Carpeta creada.")
    
    # Verificar carpeta de resultados
    if not os.path.exists("resultados"):
        os.makedirs("resultados", exist_ok=True)
    
    # Mostrar menú principal
    main_menu()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 Programa interrumpido por el usuario.")
    except Exception as e:
        print(f"\n❌ Error inesperado: {str(e)}")
        import traceback
        traceback.print_exc()