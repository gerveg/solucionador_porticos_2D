import streamlit as st
import pandas as pd
import numpy as np
import json

# 1. Configuración de página y Título (ESIA Zacatenco)
st.set_page_config(page_title="Solver Pórticos 2D", layout="wide")
st.title("Solver Estructural Pórticos 2D - ESIA Zacatenco")

# --- FUNCIONALIDAD: CARGA DE ARCHIVO JSON ---
st.subheader("📁 Carga de Datos")
archivo_cargado = st.file_uploader("Arrastra aquí tu archivo .json de un problema previo", type=["json"])

# 2. Inicialización de la memoria (Session State)
if 'df_nodos' not in st.session_state:
    st.session_state.df_nodos = pd.DataFrame(columns=["ID Nodo", "X", "Y"])
if 'df_elem' not in st.session_state:
    st.session_state.df_elem = pd.DataFrame(columns=["ID Elem", "Nodo Inicial", "Nodo Final", "E", "A", "I"])

# Lógica para inyectar datos del JSON a las tablas visuales
if archivo_cargado is not None:
    try:
        datos_json = json.load(archivo_cargado)
        
        # Procesar Nodos del JSON
        nuevos_nodos = []
        for k, v in datos_json.get('nodos', {}).items():
            nuevos_nodos.append({"ID Nodo": int(k), "X": v['coords'][0], "Y": v['coords'][1]})
        st.session_state.df_nodos = pd.DataFrame(nuevos_nodos)

        # Procesar Elementos y Propiedades del JSON
        nuevos_elem = []
        for k, v in datos_json.get('elementos', {}).items():
            props = datos_json.get('propiedades', {}).get(k, {'E': 1.0, 'A': 1.0, 'I': 1.0})
            nuevos_elem.append({
                "ID Elem": int(k), 
                "Nodo Inicial": v['nodos'][0], 
                "Nodo Final": v['nodos'][1],
                "E": props['E'], "A": props['A'], "I": props['I']
            })
        st.session_state.df_elem = pd.DataFrame(nuevos_elem)
        st.success("Archivo cargado con éxito. Los datos se han inyectado en las tablas.")
    except Exception as e:
        st.error(f"Error al leer el JSON: {e}")

# 3. Interfaz de Tablas
st.divider()
col1, col2 = st.columns([1, 2])

with col1:
    st.subheader("1. Nodos")
    edit_nodos = st.data_editor(st.session_state.df_nodos, num_rows="dynamic", use_container_width=True, key="editor_nodos")

with col2:
    st.subheader("2 y 3. Elementos")
    
    # --- FUNCIONALIDAD: PROPIEDADES GLOBALES ---
    usar_global = st.checkbox("Usar mismas propiedades (E, A, I) para todos los elementos", value=False)
    
    if usar_global:
        c1, c2, c3 = st.columns(3)
        e_global = c1.number_input("E (Módulo Elástico)", value=2000000.0)
        a_global = c2.number_input("A (Área)", value=1.0)
        i_global = c3.number_input("I (Inercia)", value=1.0)
        
        # Ocultamos columnas E, A, I de la tabla para no confundir
        columnas_visibles = ["ID Elem", "Nodo Inicial", "Nodo Final"]
    else:
        columnas_visibles = ["ID Elem", "Nodo Inicial", "Nodo Final", "E", "A", "I"]

    edit_elem = st.data_editor(st.session_state.df_elem, column_order=columnas_visibles, num_rows="dynamic", use_container_width=True, key="editor_elem")

st.divider()

# 4. Generación de Diccionarios (Preparación para Celda 2)
if st.button("Preparar Modelado para Cálculo"):
    nodos = {}
    for _, row in edit_nodos.iterrows():
        try:
            nid = int(row["ID Nodo"])
            nodos[nid] = {'coords': (float(row["X"]), float(row["Y"]))}
        except: continue
            
    elementos = {}
    propiedades = {}
    for _, row in edit_elem.iterrows():
        try:
            eid = int(row["ID Elem"])
            ni = int(row["Nodo Inicial"])
            nf = int(row["Nodo Final"])
            
            if ni in nodos and nf in nodos:
                xi, yi = nodos[ni]['coords']
                xf, yf = nodos[nf]['coords']
                dx, dy = xf - xi, yf - yi
                L = np.sqrt(dx**2 + dy**2)
                
                # Clasificación idéntica a tu código original
                if abs(dx) < 1e-9: tipo = "Columna"
                elif abs(dy) < 1e-9: tipo = "Viga"
                else: tipo = "Diagonal"
                
                elementos[eid] = {'nodos': (ni, nf), 'L': L, 'cx': dx/L, 'cy': dy/L, 'tipo': tipo}
                
                # Asignación de propiedades según elección del usuario
                if usar_global:
                    propiedades[eid] = {'E': e_global, 'A': a_global, 'I': i_global}
                else:
                    propiedades[eid] = {'E': float(row["E"]), 'A': float(row["A"]), 'I': float(row["I"])}
        except: continue
            
    st.session_state.nodos_final = nodos
    st.session_state.elementos_final = elementos
    st.session_state.propiedades_final = propiedades
    
    st.success(f"Modelo verificado: {len(nodos)} nodos y {len(elementos)} elementos listos.")
    
    # Previsualización de diccionarios (Para tu control)
    with st.expander("Ver estructura de datos generada"):
        st.json({"nodos": nodos, "elementos": elementos, "propiedades": propiedades})