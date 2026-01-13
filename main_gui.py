import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext, filedialog, simpledialog
import threading
import time
import os
from datetime import datetime
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure
import pandas as pd
import numpy as np
from functions import *

# Configuración
DATA_FOLDER = "data"

class CryptoAnalyzerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Sistema de Análisis de Criptomonedas")
        self.root.geometry("1400x800")
        
        # Variables de estado
        self.analizando = False
        self.hilo_analisis = None
        self.resultados_actuales = []
        self.criptos_disponibles = []
        
        # Configurar estilo
        self.setup_styles()
        
        # Crear interfaz
        self.setup_ui()
        
        # Verificar archivos al inicio
        self.verificar_archivos_inicio()
        
        # Cargar criptomonedas disponibles
        self.actualizar_lista_criptos()
    
    def setup_styles(self):
        """Configurar estilos para la interfaz"""
        style = ttk.Style()
        style.theme_use('clam')
        
        # Colores personalizados
        style.configure('TButton', font=('Arial', 10))
        style.configure('Title.TLabel', font=('Arial', 12, 'bold'))
        style.configure('Status.TLabel', font=('Arial', 10, 'bold'))
        
        # Colores
        self.colors = {
            'compra': '#4CAF50',
            'venta': '#F44336',
            'mantener': '#FFC107',
            'panel': '#f0f0f0',
            'texto': '#333333'
        }
    
    def setup_ui(self):
        """Configurar la interfaz de usuario"""
        # Frame principal
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # ===== PANEL IZQUIERDO (CONTROLES) =====
        # Frame para panel izquierdo
        left_container = ttk.Frame(main_frame, width=350)
        left_container.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 5))
        left_container.pack_propagate(False)  # Mantener el ancho fijo
        
        # LabelFrame para controles (sin scroll por ahora, lo haremos más simple)
        left_panel = ttk.LabelFrame(left_container, text="CONTROLES", width=340)
        left_panel.pack(fill=tk.BOTH, expand=True)
        
        # Frame interno para organizar contenido
        inner_frame = ttk.Frame(left_panel)
        inner_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Canvas y scrollbar para el contenido
        canvas = tk.Canvas(inner_frame)
        scrollbar = ttk.Scrollbar(inner_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw", width=320)
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Empacar canvas y scrollbar
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # ===== CONTENIDO DEL PANEL IZQUIERDO =====
        # Sección: Actualización de archivos CSV
        update_frame = ttk.LabelFrame(scrollable_frame, text="📁 GESTIÓN DE ARCHIVOS", padding=10)
        update_frame.pack(fill=tk.X, pady=(5, 10))
        
        # Botón para subir CSV
        self.btn_subir_csv = ttk.Button(
            update_frame,
            text="📁 SUBIR ARCHIVO CSV",
            command=self.subir_csv_cripto,
            width=30
        )
        self.btn_subir_csv.pack(pady=(0, 5))
        
        # Lista de criptomonedas disponibles
        ttk.Label(update_frame, text="Criptomonedas disponibles:", font=('Arial', 9, 'bold')).pack(anchor=tk.W)
        
        self.cripto_listbox = tk.Listbox(update_frame, height=6, font=('Arial', 9))
        self.cripto_listbox.pack(fill=tk.X, pady=(5, 0))
        
        # Botón para refrescar lista
        ttk.Button(
            update_frame,
            text="🔄 Actualizar lista",
            command=self.actualizar_lista_criptos,
            width=20
        ).pack(pady=(5, 0))
        
        # Separador
        ttk.Separator(scrollable_frame, orient='horizontal').pack(fill=tk.X, pady=10)
        
        # Sección: Análisis
        analysis_frame = ttk.LabelFrame(scrollable_frame, text="📊 ANÁLISIS", padding=10)
        analysis_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Botón Análisis Completo
        self.btn_analisis_completo = ttk.Button(
            analysis_frame,
            text="📈 ANÁLISIS COMPLETO",
            command=self.realizar_analisis_completo,
            width=30
        )
        self.btn_analisis_completo.pack(pady=(0, 5))
        
        # Frame para selección de criptomonedas
        ttk.Label(analysis_frame, text="Seleccionar criptomonedas:", font=('Arial', 9, 'bold')).pack(anchor=tk.W, pady=(5, 0))
        
        # Frame para checkbuttons con scroll propio si hay muchas
        check_container = ttk.Frame(analysis_frame, height=120)
        check_container.pack(fill=tk.BOTH, expand=False, pady=(5, 10))
        
        # Canvas para checkbuttons
        check_canvas = tk.Canvas(check_container, height=120)
        check_scrollbar = ttk.Scrollbar(check_container, orient="vertical", command=check_canvas.yview)
        self.cripto_check_frame = ttk.Frame(check_canvas)
        
        self.cripto_check_frame.bind(
            "<Configure>",
            lambda e: check_canvas.configure(scrollregion=check_canvas.bbox("all"))
        )
        
        check_canvas.create_window((0, 0), window=self.cripto_check_frame, anchor="nw")
        check_canvas.configure(yscrollcommand=check_scrollbar.set)
        
        check_canvas.pack(side="left", fill="both", expand=True)
        check_scrollbar.pack(side="right", fill="y")
        
        # Checkbuttons se crearán dinámicamente
        self.cripto_vars = {}
        
        # Separador
        ttk.Separator(scrollable_frame, orient='horizontal').pack(fill=tk.X, pady=10)
        
        # Sección: Exportación
        export_frame = ttk.LabelFrame(scrollable_frame, text="💾 EXPORTACIÓN", padding=10)
        export_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Frame para botones de exportación
        export_buttons_frame = ttk.Frame(export_frame)
        export_buttons_frame.pack(fill=tk.X)
        
        # Botón Exportar a PDF
        self.btn_export_pdf = ttk.Button(
            export_buttons_frame,
            text="📄 EXPORTAR A PDF",
            command=self.exportar_a_pdf,
            width=20,
            state='disabled'
        )
        self.btn_export_pdf.pack(side=tk.LEFT, padx=(0, 5), pady=5)
        
        # Botón Exportar resultados
        self.btn_export_results = ttk.Button(
            export_buttons_frame,
            text="📊 EXPORTAR",
            command=self.exportar_resultados,
            width=15,
            state='disabled'
        )
        self.btn_export_results.pack(side=tk.LEFT, pady=5)
        
        # Separador
        ttk.Separator(scrollable_frame, orient='horizontal').pack(fill=tk.X, pady=10)
        
        # Sección: Estado
        status_frame = ttk.LabelFrame(scrollable_frame, text="📊 ESTADO", padding=10)
        status_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Estado actual
        estado_row = ttk.Frame(status_frame)
        estado_row.pack(fill=tk.X, pady=(0, 5))
        ttk.Label(estado_row, text="Estado:", font=('Arial', 9), width=10).pack(side=tk.LEFT)
        self.estado_label = ttk.Label(estado_row, text="Listo", foreground="green", font=('Arial', 9, 'bold'))
        self.estado_label.pack(side=tk.LEFT)
        
        # Última actualización
        ultima_row = ttk.Frame(status_frame)
        ultima_row.pack(fill=tk.X, pady=(0, 5))
        ttk.Label(ultima_row, text="Última actualización:", font=('Arial', 9), width=20).pack(side=tk.LEFT)
        self.ultima_actualizacion = ttk.Label(ultima_row, text="Nunca", font=('Arial', 9))
        self.ultima_actualizacion.pack(side=tk.LEFT)
        
        # Registros analizados
        analizadas_row = ttk.Frame(status_frame)
        analizadas_row.pack(fill=tk.X, pady=(0, 5))
        ttk.Label(analizadas_row, text="Criptomonedas analizadas:", font=('Arial', 9), width=20).pack(side=tk.LEFT)
        self.criptos_analizadas_label = ttk.Label(analizadas_row, text="0", font=('Arial', 9))
        self.criptos_analizadas_label.pack(side=tk.LEFT)
        
        # Separador
        ttk.Separator(scrollable_frame, orient='horizontal').pack(fill=tk.X, pady=10)
        
        # Botón Salir
        ttk.Button(
            scrollable_frame,
            text="❌ SALIR",
            command=self.salir,
            width=30
        ).pack(pady=(0, 5))
        
        # ===== PANEL DERECHO (RESULTADOS Y GRÁFICOS) =====
        # Notebook (pestañas)
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # Pestaña 1: Resumen
        tab_resumen = ttk.Frame(self.notebook)
        self.notebook.add(tab_resumen, text="📋 RESUMEN")
        
        # Texto de resumen con scroll
        self.texto_resumen = scrolledtext.ScrolledText(
            tab_resumen, 
            wrap=tk.WORD,
            font=('Consolas', 10)
        )
        self.texto_resumen.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Pestaña 2: Resultados detallados
        tab_detalles = ttk.Frame(self.notebook)
        self.notebook.add(tab_detalles, text="📊 RESULTADOS")
        
        # Frame para la tabla
        table_frame = ttk.Frame(tab_detalles)
        table_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Treeview para resultados
        columns = ('Cripto', 'Precio', 'Tendencia', 'Media', 'Predicción', 'Cambio%', 'Decisión', 'Confianza')
        self.tree_resultados = ttk.Treeview(table_frame, columns=columns, show='headings', height=15)
        
        # Configurar columnas
        col_widths = [100, 90, 90, 90, 100, 80, 120, 80]
        col_anchors = [tk.W, tk.E, tk.CENTER, tk.E, tk.E, tk.CENTER, tk.CENTER, tk.CENTER]
        
        for col, width, anchor in zip(columns, col_widths, col_anchors):
            self.tree_resultados.heading(col, text=col)
            self.tree_resultados.column(col, width=width, anchor=anchor)
        
        # Scrollbars
        vsb = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree_resultados.yview)
        hsb = ttk.Scrollbar(table_frame, orient="horizontal", command=self.tree_resultados.xview)
        self.tree_resultados.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        
        # Grid layout
        self.tree_resultados.grid(row=0, column=0, sticky='nsew')
        vsb.grid(row=0, column=1, sticky='ns')
        hsb.grid(row=1, column=0, sticky='ew')
        
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)
        
        # Pestaña 3: Gráficos
        tab_graficos = ttk.Frame(self.notebook)
        self.notebook.add(tab_graficos, text="📈 GRÁFICOS")
        
        # Frame para controles de gráficos
        graph_controls = ttk.Frame(tab_graficos)
        graph_controls.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Label(graph_controls, text="Tipo de gráfico:").pack(side=tk.LEFT, padx=(0, 5))
        
        self.graph_var = tk.StringVar(value="Precio histórico")
        graph_types = ["Precio histórico", "Comparación", "Tendencias", "Volumen", "Análisis técnico"]
        self.graph_combo = ttk.Combobox(graph_controls, textvariable=self.graph_var, values=graph_types, width=20, state='readonly')
        self.graph_combo.pack(side=tk.LEFT, padx=(0, 10))
        
        self.graph_combo.bind('<<ComboboxSelected>>', self.actualizar_grafico)
        
        ttk.Label(graph_controls, text="Criptomoneda:").pack(side=tk.LEFT, padx=(0, 5))
        
        self.cripto_graph_var = tk.StringVar(value="")
        self.cripto_combo = ttk.Combobox(graph_controls, textvariable=self.cripto_graph_var, width=15, state='readonly')
        self.cripto_combo.pack(side=tk.LEFT, padx=(0, 10))
        
        self.cripto_combo.bind('<<ComboboxSelected>>', self.actualizar_grafico)
        
        ttk.Button(
            graph_controls,
            text="Actualizar gráfico",
            command=self.actualizar_grafico
        ).pack(side=tk.LEFT)
        
        ttk.Button(
            graph_controls,
            text="Guardar imagen",
            command=self.guardar_grafico
        ).pack(side=tk.LEFT, padx=(10, 0))
        
        # Frame para el gráfico
        self.graph_frame = ttk.Frame(tab_graficos)
        self.graph_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=(0, 5))
        
        # Pestaña 4: Logs
        tab_logs = ttk.Frame(self.notebook)
        self.notebook.add(tab_logs, text="📝 LOGS")
        
        self.texto_logs = scrolledtext.ScrolledText(
            tab_logs,
            wrap=tk.WORD,
            font=('Consolas', 9)
        )
        self.texto_logs.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Barra de progreso
        self.progress_bar = ttk.Progressbar(
            self.root, 
            mode='indeterminate',
            length=400
        )
        self.progress_bar.pack(side=tk.BOTTOM, fill=tk.X, padx=10, pady=(0, 10))
        
        # Inicializar gráfico vacío
        self.inicializar_grafico()
    
    def inicializar_grafico(self):
        """Inicializar un gráfico vacío"""
        self.fig = Figure(figsize=(10, 6), dpi=100)
        self.ax = self.fig.add_subplot(111)
        self.ax.text(0.5, 0.5, 'Selecciona una criptomoneda y tipo de gráfico\npara visualizar los datos',
                    horizontalalignment='center', verticalalignment='center',
                    transform=self.ax.transAxes, fontsize=12, color='gray')
        self.ax.set_xticks([])
        self.ax.set_yticks([])
        
        # Crear canvas
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.graph_frame)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        # Barra de herramientas
        self.toolbar = NavigationToolbar2Tk(self.canvas, self.graph_frame)
        self.toolbar.update()
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    
    def verificar_archivos_inicio(self):
        """Verificar archivos al iniciar la aplicación"""
        self.log("Verificando archivos de datos...")
        
        if not os.path.exists(DATA_FOLDER):
            os.makedirs(DATA_FOLDER)
            self.log(f"Creada carpeta: {DATA_FOLDER}")
        
        self.log("Verificación completada\n")
    
    def actualizar_lista_criptos(self):
        """Actualizar lista de criptomonedas disponibles"""
        self.criptos_disponibles = listar_criptomonedas_disponibles(DATA_FOLDER)
        
        # Actualizar Listbox
        self.cripto_listbox.delete(0, tk.END)
        for cripto in self.criptos_disponibles:
            self.cripto_listbox.insert(tk.END, cripto)
        
        # Actualizar checkbuttons
        for widget in self.cripto_check_frame.winfo_children():
            widget.destroy()
        
        self.cripto_vars = {}
        if self.criptos_disponibles:
            for cripto in self.criptos_disponibles:
                var = tk.BooleanVar(value=True)
                self.cripto_vars[cripto] = var
                cb = ttk.Checkbutton(self.cripto_check_frame, text=cripto, variable=var)
                cb.pack(anchor=tk.W, pady=2)
        else:
            ttk.Label(self.cripto_check_frame, text="No hay criptomonedas disponibles", 
                     font=('Arial', 9, 'italic')).pack()
        
        # Actualizar combo de gráficos
        self.cripto_combo['values'] = self.criptos_disponibles
        if self.criptos_disponibles:
            self.cripto_graph_var.set(self.criptos_disponibles[0])
        
        self.log(f"Lista de criptomonedas actualizada: {len(self.criptos_disponibles)} disponibles")
    
    def log(self, mensaje):
        """Agregar mensaje al log"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_msg = f"[{timestamp}] {mensaje}\n"
        
        self.texto_logs.insert(tk.END, log_msg)
        self.texto_logs.see(tk.END)
        self.root.update_idletasks()
    
    def actualizar_estado(self, mensaje, color="green"):
        """Actualizar estado del sistema"""
        self.estado_label.config(text=mensaje, foreground=color)
        self.log(f"Estado: {mensaje}")
    
    def actualizar_ultima(self):
        """Actualizar última actualización"""
        ahora = datetime.now().strftime("%H:%M:%S")
        self.ultima_actualizacion.config(text=f"{ahora}")
    
    def obtener_criptos_seleccionadas(self):
        """Obtener lista de criptomonedas seleccionadas"""
        return [cripto for cripto, var in self.cripto_vars.items() if var.get() and cripto in self.criptos_disponibles]
    
    def subir_csv_cripto(self):
        """Abre diálogo para subir archivo CSV y seleccionar criptomoneda"""
        # Abrir diálogo para seleccionar archivo
        ruta_archivo = filedialog.askopenfilename(
            title="Seleccionar archivo CSV",
            filetypes=[
                ("Archivos CSV", "*.csv"),
                ("Todos los archivos", "*.*")
            ]
        )
        
        if not ruta_archivo:
            return  # Usuario canceló
        
        try:
            self.log(f"📁 Subiendo archivo: {os.path.basename(ruta_archivo)}")
            
            # Procesar el archivo CSV
            resultado = procesar_csv_subido(ruta_archivo)
            
            if not resultado['success']:
                messagebox.showerror(
                    "Error en formato",
                    f"No se pudo procesar el archivo:\n\n{resultado['message']}"
                )
                return
            
            # Mostrar ventana para seleccionar/crear criptomoneda
            self.mostrar_seleccion_cripto_para_csv(resultado['df'], ruta_archivo)
            
        except Exception as e:
            messagebox.showerror("Error", f"Error al procesar archivo:\n{str(e)}")
            import traceback
            self.log(f"Error subiendo CSV: {traceback.format_exc()}")
    
    def mostrar_seleccion_cripto_para_csv(self, df, ruta_archivo):
        """Muestra ventana para seleccionar a qué criptomoneda corresponde el CSV"""
        # Crear ventana emergente
        ventana_seleccion = tk.Toplevel(self.root)
        ventana_seleccion.title("Seleccionar Criptomoneda")
        ventana_seleccion.geometry("500x450")
        ventana_seleccion.configure(bg="#f0f0f0")
        ventana_seleccion.transient(self.root)
        ventana_seleccion.grab_set()  # Ventana modal
        
        # Centrar ventana
        ventana_seleccion.update_idletasks()
        width = ventana_seleccion.winfo_width()
        height = ventana_seleccion.winfo_height()
        x = (ventana_seleccion.winfo_screenwidth() // 2) - (width // 2)
        y = (ventana_seleccion.winfo_screenheight() // 2) - (height // 2)
        ventana_seleccion.geometry(f"{width}x{height}+{x}+{y}")
        
        # Título
        tk.Label(
            ventana_seleccion,
            text="📁 ASIGNAR DATOS A CRIPTOMONEDA",
            font=("Arial", 14, "bold"),
            bg="#f0f0f0",
            fg="#333"
        ).pack(pady=(20, 10))
        
        # Información del archivo
        info_frame = tk.Frame(ventana_seleccion, bg="#e8f4f8", relief=tk.RAISED, bd=2)
        info_frame.pack(fill=tk.X, padx=20, pady=10)
        
        archivo_nombre = os.path.basename(ruta_archivo)
        tk.Label(
            info_frame,
            text=f"📄 Archivo: {archivo_nombre}",
            font=("Arial", 10),
            bg="#e8f4f8",
            fg="#555"
        ).pack(pady=5, anchor=tk.W, padx=10)
        
        tk.Label(
            info_frame,
            text=f"📊 Registros: {len(df)}",
            font=("Arial", 10),
            bg="#e8f4f8",
            fg="#555"
        ).pack(pady=5, anchor=tk.W, padx=10)
        
        if 'Date' in df.columns:
            try:
                fecha_min = df['Date'].min().strftime('%d/%m/%Y')
                fecha_max = df['Date'].max().strftime('%d/%m/%Y')
                tk.Label(
                    info_frame,
                    text=f"📅 Período: {fecha_min} - {fecha_max}",
                    font=("Arial", 10),
                    bg="#e8f4f8",
                    fg="#555"
                ).pack(pady=5, anchor=tk.W, padx=10)
            except:
                pass
        
        # Frame para selección
        seleccion_frame = tk.Frame(ventana_seleccion, bg="#f0f0f0")
        seleccion_frame.pack(pady=15)
        
        tk.Label(
            seleccion_frame,
            text="Selecciona una opción:",
            font=("Arial", 11, "bold"),
            bg="#f0f0f0",
            fg="#333"
        ).pack(pady=(0, 10))
        
        # Variable para el método de selección
        self.metodo_seleccion = tk.StringVar(value="existente")
        
        # Opción 1: Usar criptomoneda existente
        opcion1_frame = tk.Frame(seleccion_frame, bg="#f0f0f0")
        opcion1_frame.pack(fill=tk.X, pady=5)
        
        tk.Radiobutton(
            opcion1_frame,
            text="📊 Usar criptomoneda existente",
            variable=self.metodo_seleccion,
            value="existente",
            bg="#f0f0f0",
            command=self.habilitar_opcion_existente,
            font=("Arial", 10)
        ).pack(anchor=tk.W)
        
        # Lista de criptomonedas existentes
        self.lista_criptos_existentes = ttk.Combobox(
            opcion1_frame,
            width=30,
            state="readonly"
        )
        self.lista_criptos_existentes.pack(pady=5, padx=20)
        self.lista_criptos_existentes.config(state='disabled')
        
        # Cargar criptomonedas existentes
        self.cargar_criptos_existentes_en_combobox()
        
        # Opción 2: Crear nueva criptomoneda
        opcion2_frame = tk.Frame(seleccion_frame, bg="#f0f0f0")
        opcion2_frame.pack(fill=tk.X, pady=5)
        
        tk.Radiobutton(
            opcion2_frame,
            text="✨ Crear nueva criptomoneda",
            variable=self.metodo_seleccion,
            value="nueva",
            bg="#f0f0f0",
            command=self.habilitar_opcion_nueva,
            font=("Arial", 10)
        ).pack(anchor=tk.W)
        
        # Campo para nombre de nueva criptomoneda
        self.frame_nueva_cripto = tk.Frame(opcion2_frame, bg="#f0f0f0")
        self.frame_nueva_cripto.pack(pady=5, padx=20, fill=tk.X)
        
        tk.Label(
            self.frame_nueva_cripto,
            text="Nombre de la nueva criptomoneda:",
            font=("Arial", 9),
            bg="#f0f0f0"
        ).pack(anchor=tk.W)
        
        self.nueva_cripto_nombre = tk.StringVar()
        self.entry_nueva_cripto = tk.Entry(
            self.frame_nueva_cripto,
            textvariable=self.nueva_cripto_nombre,
            font=("Arial", 10),
            width=30,
            state='disabled'
        )
        self.entry_nueva_cripto.pack(pady=2, fill=tk.X)
        
        # Botones
        botones_frame = tk.Frame(ventana_seleccion, bg="#f0f0f0")
        botones_frame.pack(pady=20)
        
        def confirmar_subida():
            metodo = self.metodo_seleccion.get()
            
            if metodo == "existente":
                nombre_cripto = self.lista_criptos_existentes.get()
                if not nombre_cripto:
                    messagebox.showwarning(
                        "Selección requerida",
                        "Selecciona una criptomoneda de la lista"
                    )
                    return
            else:  # nueva
                nombre_cripto = self.nueva_cripto_nombre.get().strip()
                if not nombre_cripto:
                    messagebox.showwarning(
                        "Nombre requerido",
                        "Ingresa un nombre para la nueva criptomoneda"
                    )
                    return
                
                # Validar nombre (no vacío, sin caracteres especiales)
                if not nombre_cripto.replace(" ", "").isalnum():
                    messagebox.showwarning(
                        "Nombre inválido",
                        "El nombre solo puede contener letras, números y espacios"
                    )
                    return
            
            # Confirmar si ya existe el archivo
            archivo_destino = os.path.join(DATA_FOLDER, f"{nombre_cripto}.csv")
            if os.path.exists(archivo_destino):
                respuesta = messagebox.askyesno(
                    "Confirmar reemplazo",
                    f"⚠️ Ya existe un archivo para '{nombre_cripto}'\n\n"
                    f"¿Desea reemplazarlo con los nuevos datos?\n\n"
                    f"Los datos anteriores se perderán."
                )
                if not respuesta:
                    return
            
            # Guardar el archivo
            ventana_seleccion.destroy()
            self.guardar_csv_con_nombre(df, nombre_cripto, archivo_destino)
        
        def cancelar():
            ventana_seleccion.destroy()
        
        tk.Button(
            botones_frame,
            text="✅ Confirmar y guardar",
            command=confirmar_subida,
            bg="#4CAF50",
            fg="white",
            font=("Arial", 10, "bold"),
            width=15
        ).pack(side=tk.LEFT, padx=10)
        
        tk.Button(
            botones_frame,
            text="❌ Cancelar",
            command=cancelar,
            bg="#f44336",
            fg="white",
            font=("Arial", 10, "bold"),
            width=15
        ).pack(side=tk.LEFT, padx=10)
        
        # Habilitar opción por defecto
        self.habilitar_opcion_existente()
    
    def habilitar_opcion_existente(self):
        """Habilitar controles para criptomoneda existente"""
        self.lista_criptos_existentes.config(state='readonly')
        self.entry_nueva_cripto.config(state='disabled')
        
        # Si hay criptomonedas existentes, seleccionar la primera
        if self.lista_criptos_existentes['values']:
            self.lista_criptos_existentes.set(self.lista_criptos_existentes['values'][0])
    
    def habilitar_opcion_nueva(self):
        """Habilitar controles para nueva criptomoneda"""
        self.lista_criptos_existentes.config(state='disabled')
        self.lista_criptos_existentes.set('')
        self.entry_nueva_cripto.config(state='normal')
        self.entry_nueva_cripto.focus()
    
    def cargar_criptos_existentes_en_combobox(self):
        """Cargar criptomonedas existentes en el combobox"""
        criptos_existentes = []
        if os.path.exists(DATA_FOLDER):
            for archivo in os.listdir(DATA_FOLDER):
                if archivo.endswith('.csv'):
                    nombre = archivo.replace('.csv', '')
                    criptos_existentes.append(nombre)
        
        if criptos_existentes:
            self.lista_criptos_existentes['values'] = criptos_existentes
        else:
            self.lista_criptos_existentes['values'] = ["No hay criptomonedas"]
            self.lista_criptos_existentes.set("No hay criptomonedas")
            self.metodo_seleccion.set("nueva")  # Cambiar a nueva por defecto si no hay existentes
    
    def guardar_csv_con_nombre(self, df, nombre_cripto, archivo_destino):
        """Guardar el CSV con el nombre de criptomoneda seleccionado"""
        try:
            self.actualizar_estado(f"Guardando datos para {nombre_cripto}...", "blue")
            
            # Asegurar que existe la carpeta data
            os.makedirs(DATA_FOLDER, exist_ok=True)
            
            # Guardar el archivo
            if guardar_csv_cripto(df, nombre_cripto, DATA_FOLDER):
                self.log(f"✅ Archivo guardado: {nombre_cripto}.csv ({len(df)} registros)")
                
                # Actualizar lista de criptomonedas
                self.actualizar_lista_criptos()
                
                # Seleccionar automáticamente la nueva criptomoneda si está seleccionable
                if nombre_cripto in self.criptos_disponibles:
                    # Marcar como seleccionada en los checkboxes
                    if nombre_cripto in self.cripto_vars:
                        self.cripto_vars[nombre_cripto].set(True)
                    
                    # Actualizar combobox de gráficos
                    self.cripto_combo['values'] = self.criptos_disponibles
                    self.cripto_graph_var.set(nombre_cripto)
                
                messagebox.showinfo(
                    "✅ Éxito",
                    f"Datos guardados correctamente para:\n\n"
                    f"📊 Criptomoneda: {nombre_cripto}\n"
                    f"📁 Archivo: {DATA_FOLDER}/{nombre_cripto}.csv\n"
                    f"📈 Registros: {len(df)}\n\n"
                    f"La criptomoneda ya está disponible para análisis."
                )
            else:
                messagebox.showerror("Error", "No se pudo guardar el archivo CSV")
                self.log(f"❌ Error al guardar archivo para {nombre_cripto}")
            
        except Exception as e:
            messagebox.showerror("Error", f"Error al guardar archivo:\n{str(e)}")
            self.log(f"❌ Error guardando CSV: {str(e)}")
            import traceback
            self.log(traceback.format_exc())
        finally:
            self.actualizar_estado("Listo", "green")
    
    def realizar_analisis_completo(self):
        """Realizar análisis completo de las criptomonedas seleccionadas"""
        criptos_seleccionadas = self.obtener_criptos_seleccionadas()
        
        if not criptos_seleccionadas:
            messagebox.showwarning("Advertencia", "Selecciona al menos una criptomoneda para analizar")
            return
        
        # Iniciar en hilo separado
        threading.Thread(
            target=self._realizar_analisis_thread,
            args=(criptos_seleccionadas,),
            daemon=True
        ).start()
    
    def _realizar_analisis_thread(self, criptos_seleccionadas):
        """Hilo para análisis completo"""
        self.progress_bar.start()
        self.actualizar_estado(f"Analizando {len(criptos_seleccionadas)} criptomonedas...", "blue")
        
        try:
            resultados = self.realizar_analisis(criptos_seleccionadas)
            
            if resultados:
                self.resultados_actuales = resultados
                
                # Actualizar interfaz en el hilo principal
                self.root.after(0, self.mostrar_resultados, resultados)
                self.root.after(0, self.actualizar_estado_analisis, len(resultados))
                
                # Habilitar botones de exportación
                self.root.after(0, lambda: self.btn_export_pdf.config(state='normal'))
                self.root.after(0, lambda: self.btn_export_results.config(state='normal'))
                
                self.log(f"Análisis completado: {len(resultados)} criptomonedas procesadas")
                
            else:
                self.root.after(0, lambda: messagebox.showwarning("Advertencia", 
                    "No se pudieron analizar las criptomonedas seleccionadas"))
            
        except Exception as e:
            self.log(f"ERROR en análisis: {str(e)}")
            import traceback
            self.log(traceback.format_exc())
            self.root.after(0, lambda: messagebox.showerror("Error", f"Error en análisis: {str(e)}"))
        
        finally:
            self.progress_bar.stop()
            self.actualizar_estado("Listo", "green")
    
    def realizar_analisis(self, criptos):
        """Realizar análisis de criptomonedas"""
        resultados = []
        
        for cripto in criptos:
            try:
                self.log(f"Analizando {cripto}...")
                
                # Importar datos
                df = importar_base_cripto(cripto, DATA_FOLDER)
                
                if df.empty or len(df) < 10:
                    self.log(f"  ⚠ Datos insuficientes para {cripto}")
                    continue
                
                # Extraer tendencia
                precio_actual, tendencia = extraer_tendencias_offline(df)
                
                # Calcular estadísticas
                estadisticas = limpieza_datos(df)
                
                # Predecir precio
                prediccion = predecir_precio(df)
                
                # Tomar decisión
                decision_info = tomar_desiciones(precio_actual, estadisticas, prediccion, tendencia)
                
                # Almacenar resultados
                resultados.append({
                    'cripto': cripto,
                    'precio_actual': precio_actual,
                    'tendencia': tendencia,
                    'media': estadisticas['media'],
                    'prediccion': prediccion['prediccion_final'],
                    'cambio': prediccion['cambio_porcentual'],
                    'decision': decision_info['decision'],
                    'confianza': decision_info['confianza'],
                    'dataframe': df,
                    'estadisticas': estadisticas,
                    'prediccion_obj': prediccion,
                    'decision_info': decision_info
                })
                
                self.log(f"  ✓ {cripto}: ${precio_actual:,.2f} - {decision_info['decision']}")
                
            except Exception as e:
                self.log(f"  ✗ ERROR {cripto}: {str(e)}")
                import traceback
                self.log(traceback.format_exc())
        
        return resultados
    
    def mostrar_resultados(self, resultados):
        """Mostrar resultados en la interfaz"""
        # Limpiar resultados anteriores
        for item in self.tree_resultados.get_children():
            self.tree_resultados.delete(item)
        
        # Actualizar treeview
        for res in resultados:
            valores = (
                res['cripto'],
                f"${res['precio_actual']:,.2f}",
                res['tendencia'],
                f"${res['media']:,.2f}",
                f"${res['prediccion']:,.2f}",
                f"{res['cambio']:+.1f}%",
                res['decision'],
                f"{res['confianza']*100:.0f}%"
            )
            
            item = self.tree_resultados.insert('', tk.END, values=valores, tags=(res['decision'],))
            
            # Configurar colores por tipo de decisión
            if 'COMPRAR' in res['decision']:
                self.tree_resultados.tag_configure('COMPRAR', background=self.colors['compra'])
                self.tree_resultados.tag_configure('COMPRAR FUERTE', background=self.colors['compra'])
            elif 'VENDER' in res['decision']:
                self.tree_resultados.tag_configure('VENDER', background=self.colors['venta'])
                self.tree_resultados.tag_configure('VENDER FUERTE', background=self.colors['venta'])
            else:
                self.tree_resultados.tag_configure('MANTENER', background=self.colors['mantener'])
        
        # Actualizar resumen
        self.actualizar_resumen(resultados)
        
        # Actualizar estado
        self.actualizar_ultima()
        
        # Actualizar combo de criptomonedas para gráficos
        if resultados:
            criptos = [r['cripto'] for r in resultados]
            self.cripto_combo['values'] = criptos
            if self.cripto_graph_var.get() not in criptos:
                self.cripto_graph_var.set(criptos[0] if criptos else "")
        
        # Cambiar a pestaña de resultados
        self.notebook.select(0)  # Pestaña de resumen
    
    def actualizar_estado_analisis(self, num_criptos):
        """Actualizar estado después del análisis"""
        self.criptos_analizadas_label.config(text=f"{num_criptos}")
        self.estado_label.config(text="Análisis completado", foreground="green")
    
    def actualizar_resumen(self, resultados):
        """Actualizar texto de resumen"""
        if not resultados:
            self.texto_resumen.delete(1.0, tk.END)
            self.texto_resumen.insert(tk.END, "No hay resultados para mostrar")
            return
        
        texto = "="*80 + "\n"
        texto += "RESUMEN DE ANÁLISIS DE CRIPTOMONEDAS\n"
        texto += "="*80 + "\n\n"
        texto += f"Fecha: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n"
        texto += f"Criptomonedas analizadas: {len(resultados)}\n"
        texto += "-"*80 + "\n\n"
        
        # Tabla de resultados
        texto += f"{'CRIPTO':<12} {'PRECIO':>12} {'TENDENCIA':>12} {'DECISIÓN':>15} {'CONFIANZA':>10}\n"
        texto += "-"*80 + "\n"
        
        for res in resultados:
            texto += f"{res['cripto']:<12} ${res['precio_actual']:>11,.2f} {res['tendencia']:>12} "
            texto += f"{res['decision']:>15} {res['confianza']*100:>9.0f}%\n"
        
        texto += "\n" + "="*80 + "\n\n"
        
        # Estadísticas
        compras = sum(1 for r in resultados if 'COMPRAR' in r['decision'])
        ventas = sum(1 for r in resultados if 'VENDER' in r['decision'])
        mantener = sum(1 for r in resultados if 'MANTENER' in r['decision'])
        
        texto += "ESTADÍSTICAS:\n"
        texto += f"  • Total analizado: {len(resultados)}\n"
        texto += f"  • Compras recomendadas: {compras}\n"
        texto += f"  • Ventas recomendadas: {ventas}\n"
        texto += f"  • Mantener: {mantener}\n\n"
        
        # Recomendación general
        if compras > ventas and compras > mantener:
            texto += "RECOMENDACIÓN GENERAL: 📈 TENDENCIA ALCISTA\n"
            texto += "  Considerar aumentar exposición a criptomonedas\n"
        elif ventas > compras and ventas > mantener:
            texto += "RECOMENDACIÓN GENERAL: 📉 TENDENCIA BAJISTA\n"
            texto += "  Considerar reducir exposición a criptomonedas\n"
        else:
            texto += "RECOMENDACIÓN GENERAL: ⚖ MERCADO NEUTRAL\n"
            texto += "  Mantener posiciones actuales\n"
        
        texto += "\n" + "="*80 + "\n\n"
        
        # Mejores oportunidades
        if compras > 0:
            compras_filtradas = [r for r in resultados if 'COMPRAR' in r['decision']]
            mejor_compra = max(compras_filtradas, key=lambda x: x['confianza'])
            texto += f"MEJOR OPORTUNIDAD DE COMPRA: {mejor_compra['cripto']}\n"
            texto += f"  • Precio actual: ${mejor_compra['precio_actual']:,.2f}\n"
            texto += f"  • Predicción: ${mejor_compra['prediccion']:,.2f} ({mejor_compra['cambio']:+.1f}%)\n"
            texto += f"  • Confianza: {mejor_compra['confianza']*100:.0f}%\n\n"
        
        if ventas > 0:
            ventas_filtradas = [r for r in resultados if 'VENDER' in r['decision']]
            mejor_venta = max(ventas_filtradas, key=lambda x: x['confianza'])
            texto += f"MEJOR OPORTUNIDAD DE VENTA: {mejor_venta['cripto']}\n"
            texto += f"  • Precio actual: ${mejor_venta['precio_actual']:,.2f}\n"
            texto += f"  • Predicción: ${mejor_venta['prediccion']:,.2f} ({mejor_venta['cambio']:+.1f}%)\n"
            texto += f"  • Confianza: {mejor_venta['confianza']*100:.0f}%\n\n"
        
        texto += "="*80 + "\n"
        texto += "ADVERTENCIA: Este análisis es informativo. Invierte bajo tu propio riesgo.\n"
        
        # Actualizar widget de texto
        self.texto_resumen.delete(1.0, tk.END)
        self.texto_resumen.insert(tk.END, texto)
    
    def actualizar_grafico(self, event=None):
        """Actualizar el gráfico según la selección"""
        if not self.resultados_actuales:
            self.log("No hay datos para mostrar gráficos")
            return
        
        cripto_seleccionada = self.cripto_graph_var.get()
        tipo_grafico = self.graph_var.get()
        
        if not cripto_seleccionada:
            return
        
        # Buscar datos de la criptomoneda seleccionada
        datos_cripto = None
        for res in self.resultados_actuales:
            if res['cripto'] == cripto_seleccionada:
                datos_cripto = res
                break
        
        if not datos_cripto:
            self.log(f"No se encontraron datos para {cripto_seleccionada}")
            return
        
        try:
            # Limpiar gráfico anterior
            self.ax.clear()
            
            if tipo_grafico == "Precio histórico":
                self.grafico_precio_historico(datos_cripto)
            elif tipo_grafico == "Comparación":
                self.grafico_comparacion()
            elif tipo_grafico == "Tendencias":
                self.grafico_tendencias(datos_cripto)
            elif tipo_grafico == "Volumen":
                self.grafico_volumen(datos_cripto)
            elif tipo_grafico == "Análisis técnico":
                self.grafico_analisis_tecnico(datos_cripto)
            
            # Ajustar layout
            self.fig.tight_layout()
            
            # Redibujar canvas
            self.canvas.draw()
            
            self.log(f"Gráfico actualizado: {tipo_grafico} - {cripto_seleccionada}")
            
        except Exception as e:
            self.log(f"Error al generar gráfico: {str(e)}")
            import traceback
            self.log(traceback.format_exc())
    
    def grafico_precio_historico(self, datos):
        """Gráfico de precio histórico"""
        df = datos['dataframe']
        
        self.ax.plot(df.index, df['Close'], label='Precio de Cierre', linewidth=2, color='blue')
        
        # Media móvil de 7 días
        if len(df) >= 7:
            ma_7 = df['Close'].rolling(window=7).mean()
            self.ax.plot(df.index, ma_7, label='MA 7 días', linestyle='--', color='orange')
        
        # Media móvil de 14 días
        if len(df) >= 14:
            ma_14 = df['Close'].rolling(window=14).mean()
            self.ax.plot(df.index, ma_14, label='MA 14 días', linestyle='--', color='green')
        
        # Precio actual
        precio_actual = datos['precio_actual']
        ultima_fecha = df.index[-1]
        self.ax.axhline(y=precio_actual, color='red', linestyle=':', alpha=0.5, label=f'Actual: ${precio_actual:,.2f}')
        
        # Predicción
        prediccion = datos['prediccion']
        self.ax.axhline(y=prediccion, color='purple', linestyle='-.', alpha=0.5, label=f'Pred: ${prediccion:,.2f}')
        
        self.ax.set_title(f'{datos["cripto"]} - Precio Histórico', fontsize=14, fontweight='bold')
        self.ax.set_xlabel('Fecha')
        self.ax.set_ylabel('Precio ($)')
        self.ax.legend()
        self.ax.grid(True, alpha=0.3)
        self.ax.tick_params(axis='x', rotation=45)
        
        # Formato de eje Y para números grandes
        self.ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'${x:,.0f}'))
    
    def grafico_comparacion(self):
        """Gráfico de comparación entre criptomonedas"""
        if len(self.resultados_actuales) < 2:
            self.ax.text(0.5, 0.5, 'Se necesitan al menos 2 criptomonedas\npara comparar',
                        horizontalalignment='center', verticalalignment='center',
                        transform=self.ax.transAxes, fontsize=12)
            self.ax.set_xticks([])
            self.ax.set_yticks([])
            return
        
        # Preparar datos
        criptos = []
        precios = []
        cambios = []
        colores = []
        
        for res in self.resultados_actuales:
            criptos.append(res['cripto'])
            precios.append(res['precio_actual'])
            cambios.append(res['cambio'])
            
            # Color basado en decisión
            if 'COMPRAR' in res['decision']:
                colores.append(self.colors['compra'])
            elif 'VENDER' in res['decision']:
                colores.append(self.colors['venta'])
            else:
                colores.append(self.colors['mantener'])
        
        # Gráfico de barras
        x_pos = range(len(criptos))
        bars = self.ax.bar(x_pos, precios, color=colores, alpha=0.7)
        
        # Añadir etiquetas de cambio
        for i, (bar, cambio) in enumerate(zip(bars, cambios)):
            height = bar.get_height()
            self.ax.text(bar.get_x() + bar.get_width()/2, height,
                        f'{cambio:+.1f}%', ha='center', va='bottom', fontweight='bold')
        
        self.ax.set_title('Comparación de Criptomonedas', fontsize=14, fontweight='bold')
        self.ax.set_xlabel('Criptomoneda')
        self.ax.set_ylabel('Precio Actual ($)')
        self.ax.set_xticks(x_pos)
        self.ax.set_xticklabels(criptos, rotation=45, ha='right')
        self.ax.grid(True, alpha=0.3, axis='y')
        
        # Formato de eje Y
        self.ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'${x:,.0f}'))
        
        # Leyenda
        from matplotlib.patches import Patch
        legend_elements = [
            Patch(facecolor=self.colors['compra'], label='Compra'),
            Patch(facecolor=self.colors['venta'], label='Venta'),
            Patch(facecolor=self.colors['mantener'], label='Mantener')
        ]
        self.ax.legend(handles=legend_elements)
    
    def grafico_tendencias(self, datos):
        """Gráfico de tendencias"""
        df = datos['dataframe']
        
        # Calcular tendencias
        ventana = min(20, len(df))
        df_tendencia = df.tail(ventana).copy()
        
        # Calcular línea de tendencia
        x = np.arange(len(df_tendencia))
        y = df_tendencia['Close'].values
        
        # Regresión lineal para tendencia
        z = np.polyfit(x, y, 1)
        p = np.poly1d(z)
        
        self.ax.plot(df_tendencia.index, y, 'o-', label='Precio', linewidth=2, markersize=4)
        self.ax.plot(df_tendencia.index, p(x), 'r--', linewidth=2, label='Tendencia')
        
        # Área de confianza
        std = np.std(y - p(x))
        self.ax.fill_between(df_tendencia.index, p(x) - std, p(x) + std, 
                            alpha=0.2, color='red', label='±1 Desv. Est.')
        
        self.ax.set_title(f'{datos["cripto"]} - Análisis de Tendencia', fontsize=14, fontweight='bold')
        self.ax.set_xlabel('Fecha')
        self.ax.set_ylabel('Precio ($)')
        self.ax.legend()
        self.ax.grid(True, alpha=0.3)
        self.ax.tick_params(axis='x', rotation=45)
        
        # Formato de eje Y
        self.ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'${x:,.0f}'))
    
    def grafico_volumen(self, datos):
        """Gráfico de volumen"""
        df = datos['dataframe']
        
        # Mostrar últimos 30 días
        df_volumen = df.tail(min(30, len(df))).copy()
        
        # Gráfico de barras de volumen
        self.ax.bar(df_volumen.index, df_volumen['Volume'], alpha=0.7, color='blue')
        
        # Línea de precio en segundo eje
        ax2 = self.ax.twinx()
        ax2.plot(df_volumen.index, df_volumen['Close'], 'r-', linewidth=2, label='Precio')
        
        self.ax.set_title(f'{datos["cripto"]} - Volumen de Transacciones', fontsize=14, fontweight='bold')
        self.ax.set_xlabel('Fecha')
        self.ax.set_ylabel('Volumen', color='blue')
        ax2.set_ylabel('Precio ($)', color='red')
        
        # Color de ejes
        self.ax.tick_params(axis='y', labelcolor='blue')
        ax2.tick_params(axis='y', labelcolor='red')
        
        self.ax.tick_params(axis='x', rotation=45)
        self.ax.grid(True, alpha=0.3, axis='x')
        
        # Formatear volumen (K, M)
        def format_volume(x, pos):
            if x >= 1e6:
                return f'{x/1e6:.1f}M'
            elif x >= 1e3:
                return f'{x/1e3:.0f}K'
            else:
                return f'{x:.0f}'
        
        self.ax.yaxis.set_major_formatter(plt.FuncFormatter(format_volume))
        ax2.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'${x:,.0f}'))
        
        # Combinar leyendas
        lines1, labels1 = self.ax.get_legend_handles_labels()
        lines2, labels2 = ax2.get_legend_handles_labels()
        self.ax.legend(lines1 + lines2, labels1 + labels2, loc='upper left')
    
    def grafico_analisis_tecnico(self, datos):
        """Gráfico de análisis técnico"""
        df = datos['dataframe']
        
        # Mostrar últimos 20 días para análisis detallado
        df_analisis = df.tail(min(20, len(df))).copy()
        
        # Crear gráfico de velas simplificado
        for i, (fecha, fila) in enumerate(df_analisis.iterrows()):
            # Línea de alto-bajo
            self.ax.plot([i, i], [fila['Low'], fila['High']], color='black', linewidth=1)
            
            # Caja de apertura-cierre
            color = 'green' if fila['Close'] >= fila['Open'] else 'red'
            self.ax.plot([i-0.3, i+0.3], [fila['Open'], fila['Open']], color=color, linewidth=3)
            self.ax.plot([i-0.3, i+0.3], [fila['Close'], fila['Close']], color=color, linewidth=3)
            
            # Rellenar si es necesario
            if abs(fila['Close'] - fila['Open']) > 0:
                self.ax.fill_between([i-0.3, i+0.3], 
                                    [fila['Open'], fila['Open']], 
                                    [fila['Close'], fila['Close']], 
                                    color=color, alpha=0.3)
        
        # Media móvil
        if len(df_analisis) >= 7:
            ma = df_analisis['Close'].rolling(window=7).mean()
            self.ax.plot(range(len(df_analisis)), ma, 'b--', linewidth=2, label='MA 7 días')
        
        self.ax.set_title(f'{datos["cripto"]} - Análisis Técnico (Velas)', fontsize=14, fontweight='bold')
        self.ax.set_xlabel('Días')
        self.ax.set_ylabel('Precio ($)')
        self.ax.set_xticks(range(len(df_analisis)))
        self.ax.set_xticklabels([d.strftime('%d/%m') for d in df_analisis.index], rotation=45)
        self.ax.legend()
        self.ax.grid(True, alpha=0.3)
        
        # Formato de eje Y
        self.ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'${x:,.0f}'))
    
    def exportar_a_pdf(self):
        """Exportar resultados a PDF"""
        if not self.resultados_actuales:
            messagebox.showwarning("Advertencia", "No hay resultados para exportar. Realiza un análisis primero.")
            return
        
        # Preguntar por el nombre del archivo
        archivo = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")],
            title="Exportar a PDF",
            initialfile=f"analisis_criptomonedas_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf"
        )
        
        if not archivo:
            return
        
        # Iniciar en hilo separado
        threading.Thread(
            target=self._exportar_pdf_thread,
            args=(archivo,),
            daemon=True
        ).start()
    
    def _exportar_pdf_thread(self, archivo):
        """Hilo para exportar a PDF"""
        self.progress_bar.start()
        self.actualizar_estado("Generando PDF...", "blue")
        
        try:
            self.log(f"Iniciando exportación a PDF: {archivo}")
            
            # Preparar resultados para exportación
            resultados_exportar = []
            for res in self.resultados_actuales:
                resultado_export = {
                    'cripto': res['cripto'],
                    'fecha_analisis': datetime.now(),
                    'precio_actual': res['precio_actual'],
                    'tendencia': res['tendencia'],
                    'estadisticas': res['estadisticas'],
                    'prediccion': res['prediccion_obj'],
                    'decision_info': res['decision_info'],
                    'dataframe': res['dataframe'],
                    'success': True
                }
                resultados_exportar.append(resultado_export)
            
            # Exportar a PDF usando la función mejorada
            archivo_pdf = exportar_a_pdf(resultados_exportar, archivo)
            
            if archivo_pdf:
                self.log(f"✓ PDF generado exitosamente: {archivo_pdf}")
                
                # Mostrar mensaje apropiado según el tipo de archivo generado
                if archivo_pdf.endswith('.pdf'):
                    mensaje = f"PDF generado exitosamente:\n{archivo_pdf}\n\nEl archivo contiene análisis completo de {len(resultados_exportar)} criptomonedas con todos los gráficos."
                else:
                    mensaje = f"Archivo TXT generado:\n{archivo_pdf}\n\nPara generar PDF real, instale ReportLab:\npip install reportlab"
                
                self.root.after(0, lambda: messagebox.showinfo("Éxito", mensaje))
            else:
                self.log("✗ No se pudo generar el archivo")
                self.root.after(0, lambda: messagebox.showerror("Error", "No se pudo generar el archivo"))
            
        except Exception as e:
            self.log(f"✗ ERROR generando PDF: {str(e)}")
            import traceback
            self.log(traceback.format_exc())
            self.root.after(0, lambda: messagebox.showerror("Error", f"Error al generar archivo:\n{str(e)}"))
        
        finally:
            self.progress_bar.stop()
            self.actualizar_estado("Listo", "green")
    
    def exportar_resultados(self):
        """Exportar resultados a CSV/JSON/PDF"""
        if not self.resultados_actuales:
            messagebox.showwarning("Advertencia", "No hay resultados para exportar. Realiza un análisis primero.")
            return
        
        # Crear ventana de selección de formato
        ventana_formato = tk.Toplevel(self.root)
        ventana_formato.title("Seleccionar Formato de Exportación")
        ventana_formato.geometry("400x250")
        ventana_formato.configure(bg="#f0f0f0")
        ventana_formato.transient(self.root)
        ventana_formato.grab_set()
        
        # Centrar ventana
        ventana_formato.update_idletasks()
        width = ventana_formato.winfo_width()
        height = ventana_formato.winfo_height()
        x = (ventana_formato.winfo_screenwidth() // 2) - (width // 2)
        y = (ventana_formato.winfo_screenheight() // 2) - (height // 2)
        ventana_formato.geometry(f"{width}x{height}+{x}+{y}")
        
        tk.Label(
            ventana_formato,
            text="Selecciona el formato de exportación:",
            font=("Arial", 12, "bold"),
            bg="#f0f0f0",
            fg="#333"
        ).pack(pady=20)
        
        formato_seleccionado = tk.StringVar(value="csv")
        
        formatos = [
            ("CSV (Excel compatible)", "csv"),
            ("JSON (para programación)", "json"),
            ("PDF (con gráficos completos)", "pdf")
        ]
        
        for texto, valor in formatos:
            tk.Radiobutton(
                ventana_formato,
                text=texto,
                variable=formato_seleccionado,
                value=valor,
                bg="#f0f0f0",
                font=("Arial", 10)
            ).pack(anchor=tk.W, padx=50, pady=5)
        
        def confirmar_exportacion():
            formato = formato_seleccionado.get()
            ventana_formato.destroy()
            
            # Iniciar en hilo separado
            threading.Thread(
                target=self._exportar_resultados_thread,
                args=(formato,),
                daemon=True
            ).start()
        
        def cancelar():
            ventana_formato.destroy()
        
        tk.Button(
            ventana_formato,
            text="✅ Exportar",
            command=confirmar_exportacion,
            bg="#4CAF50",
            fg="white",
            font=("Arial", 10, "bold"),
            width=15
        ).pack(side=tk.LEFT, padx=20, pady=20)
        
        tk.Button(
            ventana_formato,
            text="❌ Cancelar",
            command=cancelar,
            bg="#f44336",
            fg="white",
            font=("Arial", 10, "bold"),
            width=15
        ).pack(side=tk.RIGHT, padx=20, pady=20)
    
    def _exportar_resultados_thread(self, formato):
        """Hilo para exportar resultados"""
        self.progress_bar.start()
        self.actualizar_estado(f"Exportando resultados ({formato.upper()})...", "blue")
        
        try:
            self.log(f"Iniciando exportación en formato {formato}")
            
            # Preparar resultados para exportación
            resultados_exportar = []
            for res in self.resultados_actuales:
                resultado_export = {
                    'cripto': res['cripto'],
                    'fecha_analisis': datetime.now(),
                    'precio_actual': res['precio_actual'],
                    'tendencia': res['tendencia'],
                    'estadisticas': res['estadisticas'],
                    'prediccion': res['prediccion_obj'],
                    'decision_info': res['decision_info'],
                    'dataframe': res['dataframe'],
                    'success': True
                }
                resultados_exportar.append(resultado_export)
            
            # Exportar usando la función general
            if formato == 'pdf':
                archivo = exportar_a_pdf(resultados_exportar)
            else:
                archivo = exportar_resultados(resultados_exportar, formato)
            
            if archivo:
                self.log(f"✓ Resultados exportados exitosamente: {archivo}")
                
                # Mensaje específico por formato
                if formato == 'pdf':
                    if archivo.endswith('.pdf'):
                        mensaje = f"PDF con gráficos generado exitosamente:\n{archivo}"
                    else:
                        mensaje = f"Archivo TXT generado:\n{archivo}\n\nPara generar PDF real, instale ReportLab:\npip install reportlab"
                else:
                    mensaje = f"Resultados exportados exitosamente:\n{archivo}"
                
                self.root.after(0, lambda: messagebox.showinfo("Éxito", mensaje))
            else:
                self.log("✗ No se pudieron exportar los resultados")
                self.root.after(0, lambda: messagebox.showerror("Error", "No se pudieron exportar los resultados"))
            
        except Exception as e:
            self.log(f"✗ ERROR exportando resultados: {str(e)}")
            self.root.after(0, lambda: messagebox.showerror("Error", f"Error al exportar resultados:\n{str(e)}"))
        
        finally:
            self.progress_bar.stop()
            self.actualizar_estado("Listo", "green")
    
    def guardar_grafico(self):
        """Guardar el gráfico actual como imagen"""
        if not hasattr(self, 'fig') or not self.fig:
            messagebox.showwarning("Advertencia", "No hay gráfico para guardar")
            return
        
        archivo = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[
                ("PNG files", "*.png"),
                ("JPEG files", "*.jpg"),
                ("PDF files", "*.pdf"),
                ("All files", "*.*")
            ],
            title="Guardar gráfico como"
        )
        
        if archivo:
            try:
                self.fig.savefig(archivo, dpi=300, bbox_inches='tight')
                self.log(f"Gráfico guardado como: {archivo}")
                messagebox.showinfo("Éxito", f"Gráfico guardado exitosamente en:\n{archivo}")
            except Exception as e:
                self.log(f"Error al guardar gráfico: {str(e)}")
                messagebox.showerror("Error", f"No se pudo guardar el gráfico:\n{str(e)}")
    
    def salir(self):
        """Salir de la aplicación"""
        if hasattr(self, 'analizando') and self.analizando:
            respuesta = messagebox.askyesno(
                "Confirmar", 
                "Hay procesos en ejecución. ¿Deseas salir de todas formas?"
            )
            if not respuesta:
                return
        
        # Cerrar todas las figuras de matplotlib
        plt.close('all')
        
        self.root.quit()
        self.root.destroy()

def main():
    """Función principal"""
    # Crear carpeta resultados si no existe
    if not os.path.exists('resultados'):
        os.makedirs('resultados')
    
    # Crear carpeta data si no existe
    if not os.path.exists(DATA_FOLDER):
        os.makedirs(DATA_FOLDER)
    
    # Crear ventana principal
    root = tk.Tk()
    
    # Configurar para que se cierre correctamente
    def on_closing():
        app.salir()
    
    root.protocol("WM_DELETE_WINDOW", on_closing)
    
    # Crear aplicación
    app = CryptoAnalyzerApp(root)
    
    # Iniciar loop principal
    root.mainloop()

if __name__ == "__main__":
    main()