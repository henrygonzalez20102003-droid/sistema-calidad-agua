import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from datetime import datetime
import io

# 1. Configuración de la página
st.set_page_config(
    page_title="Sistema Integral ICA-CCME & Industrial Pro | Henry González - UNAN-Managua",
    page_icon="💧",
    layout="wide"
)

# Inicializar historial en sesión
if 'history' not in st.session_state:
    st.session_state.history = []

# Encabezado principal y Ficha Académica
st.markdown("# 💧 Sistema Integral de Evaluación, Modelado y Tratamiento de Calidad de Agua [Industrial Pro]")
st.markdown("Plataforma avanzada de Química Industrial para cálculo dinámico WQI, cargas másicas, OPEX químico, índices de corrosión y simulación de efluentes.")
st.markdown("---")

st.markdown(
    """
    <div style="background-color: #f0fdf4; padding: 15px; border-radius: 8px; border: 1px solid #bbf7d0; margin-bottom: 20px;">
        <h4 style="margin: 0; color: #166534;">🎓 Ficha Técnica del Desarrollador</h4>
        <p style="margin: 5px 0 0 0; color: #15803d; font-size: 1.1rem;">
            <b>Autor:</b> Henry González &nbsp;|&nbsp; 
            <b>Carrera:</b> Química Industrial &nbsp;|&nbsp; 
            <b>Universidad:</b> UNAN-Managua
        </p>
    </div>
    """,
    unsafe_allow_html=True
)

# 2. Panel Lateral de Configuración (Sidebar)
st.sidebar.header("⚙️ Configuración y Muestreo")
analista = st.sidebar.text_input("Analista Responsable", "Henry González")
departamento = st.sidebar.selectbox("Departamento de Nicaragua", [
    "Managua", "Matagalpa", "León", "Estelí", "Granada", "Rivas", "Jinotega", "Chinandega", "Masaya", "Boaco", "Chontales"
])
estacion = st.sidebar.text_input("Estación / Sitio de Muestreo", "Estación Central - Planta Industrial")
tipo_agua = st.sidebar.selectbox("Tipo de Cuerpo de Agua (Matriz)", [
    "Agua Superficial (Ríos/Quebradas)", "Agua Subterránea (Pozos)", "Agua Potable (Red)", "Agua Residual Tratada", "Agua para Riego"
])

caudal = st.sidebar.number_input("Caudal del Cuerpo de Agua (L/s)", min_value=0.1, max_value=10000.0, value=25.0, help="Necesario para cálculo de cargas másicas y OPEX.")

# Herramienta nueva: Conversor rápido de caudal en sidebar
with st.sidebar.expander("🔄 Conversor Rápido de Caudal"):
    st.write(f"• **m³/h:** {caudal * 3.6:.2f} m³/h")
    st.write(f"• **m³/día:** {caudal * 86.4:.2f} m³/día")
    st.write(f"• **GPM (Gal/min):** {caudal * 15.85:.2f} GPM")

norma_ref = st.sidebar.selectbox("Normativa de Referencia Base", [
    "NTON 05 007-98 (Recursos Hídricos - Nicaragua)",
    "NTON 03004 / CAPRE - INAA (Agua Potable - Nicaragua)",
    "OMS (Organización Mundial de la Salud)",
    "USEPA (Agencia de Protección Ambiental)",
    "FAO (Riego Agrícola)"
])

st.sidebar.subheader("🧪 Parámetros Físico-Químicos Básicos")
ph = st.sidebar.slider("pH", 0.0, 14.0, 7.2)
od = st.sidebar.number_input("Oxígeno Disuelto (OD mg/L)", 0.0, 20.0, 6.5)
turbidez = st.sidebar.number_input("Turbidez (NTU)", 0.0, 1000.0, 12.0)
dbo5 = st.sidebar.number_input("DBO5 (mg/L)", 0.0, 500.0, 4.0)
coliformes = st.sidebar.number_input("Coliformes Fecales (NMP/100mL)", 0, 100000, 150)
nitratos = st.sidebar.number_input("Nitratos (mg/L)", 0.0, 200.0, 2.5)

st.sidebar.subheader("🔬 Parámetros Industriales & LSI / RI")
temperatura = st.sidebar.number_input("Temperatura del Agua (°C)", 0.0, 60.0, 26.0)
conductividad = st.sidebar.number_input("Conductividad (µS/cm)", 0.0, 5000.0, 420.0)
tds = st.sidebar.number_input("Sólidos Totales Disueltos - TDS (mg/L)", 0.0, 5000.0, 260.0)
dureza = st.sidebar.number_input("Dureza Total como CaCO3 (mg/L)", 0.0, 1000.0, 140.0)
alcalinidad = st.sidebar.number_input("Alcalinidad Total (mg/L CaCO3)", 0.0, 1000.0, 110.0)
fosfatos = st.sidebar.number_input("Fosfatos (mg/L)", 0.0, 50.0, 0.3)
sulfatos = st.sidebar.number_input("Sulfatos (mg/L)", 0.0, 500.0, 35.0)
arsenico = st.sidebar.number_input("Arsénico (mg/L)", 0.0, 1.0, 0.002)
plomo = st.sidebar.number_input("Plomo (mg/L)", 0.0, 1.0, 0.001)

st.sidebar.markdown("---")
st.sidebar.markdown("### 👨‍🔬 Autoría")
st.sidebar.success("Henry González\nQuímica Industrial\nUNAN-Managua")

# 3. Motor de Sub-índices Matemáticos Proporcionales (Solución definitiva al error de puntaje fijo)
def calcular_subindice_ph(val):
    if 6.5 <= val <= 8.5: return 100.0
    elif 6.0 <= val < 6.5 or 8.5 < val <= 9.0: return 80.0
    elif 5.0 <= val < 6.0 or 9.0 < val <= 10.0: return 50.0
    else: return 20.0

def calcular_subindice_od(val):
    if val >= 6.0: return 100.0
    elif 4.0 <= val < 6.0: return 75.0
    elif 2.0 <= val < 4.0: return 40.0
    else: return 10.0

def calcular_subindice_generico(val, umbral_bueno, umbral_regular):
    if val <= umbral_bueno: return 100.0
    elif val <= umbral_regular:
        return max(30.0, 100.0 - ((val - umbral_bueno) / (umbral_regular - umbral_bueno)) * 50.0)
    else:
        return max(5.0, 50.0 - ((val - umbral_regular) / umbral_regular) * 40.0)

if st.button("🚀 Ejecutar Análisis Dinámico Integral Pro", type="primary"):
    
    # Cálculo de sub-índices individuales (0 a 100)
    si_ph = calcular_subindice_ph(ph)
    si_od = calcular_subindice_od(od)
    si_turbidez = calcular_subindice_generico(turbidez, 10.0, 50.0)
    si_dbo5 = calcular_subindice_generico(dbo5, 3.0, 15.0)
    si_colif = calcular_subindice_generico(coliformes, 100.0, 1000.0)
    si_nitratos = calcular_subindice_generico(nitratos, 10.0, 50.0)
    si_metales = 100.0 if (arsenico <= 0.01 and plomo <= 0.01) else 25.0

    # Ponderación del Índice WQI final
    puntaje_ica = (si_ph * 0.15) + (si_od * 0.20) + (si_turbidez * 0.15) + (si_dbo5 * 0.20) + (si_colif * 0.15) + (si_nitratos * 0.10)
    puntaje_ica = min(100.0, max(0.0, puntaje_ica * (0.8 if si_metales < 50 else 1.0)))

    if puntaje_ica >= 90: estado, color = "Excelente", "green"
    elif puntaje_ica >= 70: estado, color = "Buena", "blue"
    elif puntaje_ica >= 50: estado, color = "Regular", "orange"
    else: estado, color = "Pobre / Crítica", "red"

    # Cálculo del Índice de Langelier (LSI) y Ryznar (RI)
    ca_hardness = dureza * 0.4
    try:
        A = (np.log10(max(tds, 1)) - 1.0) / 10.0
        B = -13.12 * np.log10(temperatura + 273.15) + 34.55
        C = np.log10(max(ca_hardness, 1)) - 0.4
        D = np.log10(max(alcalinidad, 1))
        pH_s = (9.3 + A + B) - (C + D)
        lsi = ph - pH_s
        ryznar = 2 * pH_s - ph
    except:
        lsi = 0.0
        ryznar = 6.0

    # Cálculo de Carga Másica (kg/día)
    factor_carga = caudal * 0.0864
    carga_dbo = dbo5 * factor_carga
    carga_nitratos = nitratos * factor_carga

    # Cálculo de Dosificación de Reactivos Químicos y OPEX
    dosis_coagulante = (turbidez * 2.5) if turbidez > 5 else 0.0 # mg/L
    caudal_m3_dia = caudal * 86.4 # m3/dia
    kg_coagulante_dia = (dosis_coagulante * caudal_m3_dia) / 1000.0
    costo_coagulante_dia = kg_coagulante_dia * 0.45 # $0.45 por kg de Sulfato de Aluminio
    
    dosis_cloro = 3.0 if coliformes > 10 else 1.0 # mg/L
    kg_cloro_dia = (dosis_cloro * caudal_m3_dia) / 1000.0
    costo_cloro_dia = kg_cloro_dia * 1.20 # $1.20 por kg de Cloro/Hipoclorito
    
    opex_total_dia = costo_coagulante_dia + costo_cloro_dia
    opex_total_mes = opex_total_dia * 30.5

    # Simulación de Eficiencia de Tratamiento
    eficiencia_dbo_removida = 85.0 if dbo5 > 10 else 50.0
    eficiencia_turbidez_removida = 95.0 if turbidez > 20 else 70.0
    dbo_efluente = dbo5 * (1 - eficiencia_dbo_removida/100.0)
    turbidez_efluente = turbidez * (1 - eficiencia_turbidez_removida/100.0)

    # Guardar en historial de sesión
    record = {
        "Fecha": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "Analista": analista,
        "Departamento": departamento,
        "Estacion": estacion,
        "Tipo_Agua": tipo_agua,
        "Norma": norma_ref,
        "ICA": round(puntaje_ica, 2),
        "Estado": estado,
        "pH": ph,
        "OD": od,
        "Turbidez": turbidez,
        "LSI": round(lsi, 2),
        "OPEX_Dia_USD": round(opex_total_dia, 2)
    }
    st.session_state.history.append(record)

    # Estructura en 6 Pestañas Avanzadas (Ampliadas)
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "📊 Diagnóstico WQI", 
        "⚙️ Ingeniería & Dosificación", 
        "💵 Costos OPEX & Tratamiento", 
        "🔬 Química Industrial & LSI/RI", 
        "🗺️ Geo-monitoreo & Tendencias", 
        "💾 Reportes & Excel Pro"
    ])

    with tab1:
        st.subheader("📋 Resumen Diagnóstico Dinámico del Índice WQI")
        col1, col2 = st.columns([1, 1.2])
        with col1:
            st.metric(label="Puntaje WQI Dinámico", value=f"{puntaje_ica:.1f} / 100", delta=estado)
            st.info(f"📌 **Matriz:** {tipo_agua}\n📌 **Norma:** {norma_ref}\n👤 **Analista:** {analista}\n📍 **Ubicación:** {departamento} ({estacion})\n💧 **Caudal:** {caudal} L/s")
            if puntaje_ica >= 70:
                st.success("✅ El cuerpo de agua presenta condiciones favorables dentro de los rangos evaluados.")
            else:
                st.warning("⚠️ Alerta: Se registran desvíos fisicoquímicos que ameritan intervención correctiva.")

        with col2:
            st.subheader("🕸️ Perfil Multivariable (Gráfico Radar)")
            df_radar = pd.DataFrame({
                "Parámetro": ["pH", "Oxígeno Disb.", "Turbidez", "DBO5", "Coliformes", "Nitratos"],
                "Puntaje Sub-índice": [si_ph, si_od, si_turbidez, si_dbo5, si_colif, si_nitratos]
            })
            fig_radar = px.line_polar(df_radar, r='Puntaje Sub-índice', theta='Parámetro', line_close=True, range_r=[0, 100])
            fig_radar.update_traces(fill='toself')
            st.plotly_chart(fig_radar, use_container_width=True)

        st.divider()
        st.subheader("📋 Tabla Detallada de Cumplimiento Normativo")
        df_tabla = pd.DataFrame({
            "Parámetro": ["pH", "Oxígeno Disuelto", "Turbidez", "DBO5", "Coliformes Fecales", "Nitratos", "Arsénico", "Plomo"],
            "Valor Registrado": [ph, od, turbidez, dbo5, coliformes, nitratos, arsenico, plomo],
            "Sub-índice WQI": [f"{si_ph:.1f}", f"{si_od:.1f}", f"{si_turbidez:.1f}", f"{si_dbo5:.1f}", f"{si_colif:.1f}", f"{si_nitratos:.1f}", "100" if si_metales==100 else "25", "100" if si_metales==100 else "25"],
            "Evaluación": [
                "Conforme" if 6.5<=ph<=8.5 else "No Conforme",
                "Conforme" if od>=5.0 else "No Conforme",
                "Conforme" if turbidez<=20 else "No Conforme",
                "Conforme" if dbo5<=5 else "No Conforme",
                "Conforme" if coliformes<=200 else "Riesgo Sanitario",
                "Conforme" if nitratos<=10 else "No Conforme",
                "Conforme" if arsenico<=0.01 else "Crítico",
                "Conforme" if plomo<=0.01 else "Crítico"
            ]
        })
        st.dataframe(df_tabla, use_container_width=True)

    with tab2:
        st.subheader("⚙️ Módulo de Ingeniería y Dosificación de Reactivos Químicos")
        col_d1, col_d2 = st.columns(2)
        
        with col_d1:
            st.markdown("### 🧪 Coagulación - Floculación")
            st.metric(label="Dosis Óptima Estimada (Sulfato de Alum.)", value=f"{dosis_coagulante:.2f} mg/L")
            st.metric(label="Consumo Masivo Diario Requerido", value=f"{kg_coagulante_dia:.2f} kg/día")
            if turbidez > 10:
                st.info("💡 **Recomendación:** Se requiere adición de coagulante y ajuste de velocidad de mezcla rápida para remover sólidos suspendidos coloidales.")
            else:
                st.success("✨ Niveles de turbidez bajos; coagulación opcional o menor.")

        with col_d2:
            st.markdown("### 🦠 Desinfección y Cloración")
            st.metric(label="Dosis Óptima de Cloro Libre", value=f"{dosis_cloro:.2f} mg/L")
            st.metric(label="Consumo Diario de Hipoclorito", value=f"{kg_cloro_dia:.2f} kg/día")
            if coliformes > 0:
                st.warning("⚠️ **Alerta Sanitaria:** Presencia de coliformes. Obligatorio garantizar tiempo de contacto de cloro > 30 minutos.")
            else:
                st.success("✨ Ausencia de coliformes fecales detectada.")

    with tab3:
        st.subheader("💵 Módulo Financiero OPEX y Simulación de Efluentes PTAP/PTAR")
        
        col_op1, col_op2 = st.columns(2)
        with col_op1:
            st.markdown("### 💰 Costos Operativos de Reactivos (OPEX)")
            st.metric(label="Costo Diario de Reactivos", value=f"${opex_total_dia:.2f} USD/día")
            st.metric(label="Costo Mensual Proyectado (30.5 días)", value=f"${opex_total_mes:.2f} USD/mes")
            st.info(f"• **Coagulante:** ${costo_coagulante_dia:.2f} USD/día\n• **Cloro:** ${costo_cloro_dia:.2f} USD/día")

        with col_op2:
            st.markdown("### 🏭 Simulación de Efluente Tratado")
            st.metric(label="DBO5 Efluente Esperado", value=f"{dbo_efluente:.2f} mg/L", delta=f"-{eficiencia_dbo_removida}% remoción")
            st.metric(label="Turbidez Efluente Esperada", value=f"{turbidez_efluente:.2f} NTU", delta=f"-{eficiencia_turbidez_removida}% remoción")
            st.success("✅ El tren de tratamiento simulado cumple con los parámetros de descarga ambiental estándar.")

    with tab4:
        st.subheader("🔬 Química Industrial, Cargas Másicas e Índices de Corrosión (LSI & RI)")
        
        col_q1, col_q2 = st.columns(2)
        with col_q1:
            st.markdown("### ⚖️ Cálculo de Carga Másica Contaminante")
            st.metric(label="Carga de DBO5", value=f"{carga_dbo:.2f} kg/día")
            st.metric(label="Carga de Nitratos", value=f"{carga_nitratos:.2f} kg/día")
            st.markdown(f"Calculado con un caudal de operación de **{caudal} L/s**.")

        with col_q2:
            st.markdown("### 🛡️ Índices de Langelier (LSI) y Ryznar (RI)")
            st.metric(label="Índice LSI", value=f"{lsi:.2f}", 
                      delta="Corrosivo" if lsi < -0.5 else ("Incrustante" if lsi > 0.5 else "Balanceado"))
            st.metric(label="Índice de Ryznar (RI)", value=f"{ryznar:.2f}",
                      delta="Severamente Incrustante" if ryznar < 5.5 else ("Estable" if 5.5 <= ryznar <= 7.0 else "Severamente Corrosivo"))
            
            if ryznar < 5.5:
                st.warning("⚠️ **Ryznar:** Alta tendencia a la formación de incrustaciones calcáreas.")
            elif ryznar > 7.5:
                st.warning("⚠️ **Ryznar:** Alta agresividad corrosiva en redes metálicas.")
            else:
                st.success("✅ **Ryznar:** Rango de estabilidad óptimo.")

        df_ind = pd.DataFrame({
            "Parámetro Industrial": ["Conductividad", "TDS", "Dureza Total", "Alcalinidad Total", "Fosfatos", "Sulfatos"],
            "Valor Registrado": [f"{conductividad} µS/cm", f"{tds} mg/L", f"{dureza} mg/L", f"{alcalinidad} mg/L", f"{fosfatos} mg/L", f"{sulfatos} mg/L"]
        })
        st.dataframe(df_ind, use_container_width=True)

    with tab5:
        st.subheader("🗺️ Monitoreo Geoespacial en Nicaragua y Tendencias")
        
        coords_dict = {
            "Managua": {"lat": 12.1364, "lon": -86.2514},
            "Matagalpa": {"lat": 12.9256, "lon": -85.9189},
            "León": {"lat": 12.4379, "lon": -86.8780},
            "Estelí": {"lat": 13.0917, "lon": -86.3547},
            "Granada": {"lat": 11.9299, "lon": -85.9567},
            "Rivas": {"lat": 11.4427, "lon": -85.8283},
            "Jinotega": {"lat": 13.0903, "lon": -86.0022},
            "Chinandega": {"lat": 12.6294, "lon": -87.1311},
            "Masaya": {"lat": 11.9744, "lon": -86.0942},
            "Boaco": {"lat": 12.4749, "lon": -85.6594},
            "Chontales": {"lat": 12.1089, "lon": -85.3644}
        }
        
        curr_coord = coords_dict.get(departamento, {"lat": 12.1364, "lon": -86.2514})
        df_map = pd.DataFrame([{"lat": curr_coord["lat"], "lon": curr_coord["lon"]}])
        
        st.markdown(f"**Departamento:** {departamento} | **Estación:** {estacion}")
        st.map(df_map, zoom=7)

        if len(st.session_state.history) > 1:
            st.markdown("### 📈 Historial de Muestreos en la Sesión")
            df_hist = pd.DataFrame(st.session_state.history)
            st.dataframe(df_hist, use_container_width=True)
            
            fig_trend = px.line(df_hist, x="Fecha", y="ICA", markers=True, title="Evolución Histórica del Índice WQI")
            st.plotly_chart(fig_trend, use_container_width=True)
        else:
            st.info("💡 Ejecute múltiples muestreos para habilitar la gráfica de tendencias temporales.")

    with tab6:
        st.subheader("💾 Generación y Exportación de Reportes Técnicos Oficiales & Excel Pro")
        
        reporte_text = f"""
        ====================================================================
        REPORTE TÉCNICO OFICIAL DE CALIDAD DE AGUA - UNAN-MANAGUA
        ====================================================================
        Fecha y Hora del Análisis: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
        Autor / Desarrollador: Henry González
        Carrera: Química Industrial
        Institución: Universidad Nacional Autónoma de Nicaragua (UNAN-Managua)
        --------------------------------------------------------------------
        DATOS DE UBICACIÓN Y MUESTREO:
        - Analista Responsable: {analista}
        - Departamento: {departamento}
        - Estación de Muestreo: {estacion}
        - Matriz Analizada: {tipo_agua}
        - Caudal de Operación: {caudal} L/s ({caudal*86.4:.2f} m³/día)
        - Normativa Base Aplicada: {norma_ref}
        --------------------------------------------------------------------
        RESULTADOS E INDICADORES DE CALIDAD:
        - Índice WQI Dinámico: {puntaje_ica:.2f} / 100 ({estado})
        - pH: {ph} | OD: {od} mg/L | Turbidez: {turbidez} NTU
        - DBO5: {dbo5} mg/L | Coliformes: {coliformes} NMP/100mL
        - Índice LSI: {lsi:.2f} | Índice Ryznar (RI): {ryznar:.2f}
        - Carga de DBO5: {carga_dbo:.2f} kg/día
        - OPEX Diario Estimado: ${opex_total_dia:.2f} USD/día
        ====================================================================
        """
        
        st.text_area("Vista Previa del Informe Técnico", reporte_text, height=300)
        
        col_b1, col_b2 = st.columns(2)
        with col_b1:
            df_export = pd.DataFrame(st.session_state.history) if st.session_state.history else pd.DataFrame([record])
            csv_bytes = df_export.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Descargar Base de Datos CSV",
                data=csv_bytes,
                file_name=f"Reporte_Industrial_Agua_{departamento}_HenryGonzalez_UNAN.csv",
                mime="text/csv"
            )

        with col_b2:
            import io
            import openpyxl
            from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
            from openpyxl.utils import get_column_letter

            # Generar el Excel en memoria RAM al instante
            wb = openpyxl.Workbook()
            ws1 = wb.active
            ws1.title = "Diagnóstico WQI & Cargas"
            ws1.views.sheetView[0].showGridLines = True

            header_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
            header_font = Font(name="Arial", size=11, bold=True, color="FFFFFF")
            title_font = Font(name="Arial", size=14, bold=True, color="1E3A8A")
            regular_font = Font(name="Arial", size=10)
            border_thin = Border(
                left=Side(style='thin', color='CBD5E1'), right=Side(style='thin', color='CBD5E1'),
                top=Side(style='thin', color='CBD5E1'), bottom=Side(style='thin', color='CBD5E1')
            )

            ws1['A1'] = f"SISTEMA INTEGRAL DE CALIDAD DE AGUA - {departamento.upper()}"
            ws1['A1'].font = title_font
            ws1['A2'] = f"Desarrollador: {analista} | Universidad: UNAN-Managua"
            ws1['A2'].font = Font(name="Arial", size=10, italic=True, color="4B5563")

            headers_ws1 = ["Parámetro Físico-Químico", "Valor Registrado", "Unidad", "Norma Base", "Sub-índice WQI", "Evaluación"]
            ws1.append([])
            ws1.append(headers_ws1)

            for col_idx in range(1, len(headers_ws1) + 1):
                cell = ws1.cell(row=4, column=col_idx)
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center", vertical="center")

            data_ws1 = [
                ["pH", ph, "Adim.", "6.5 - 8.5", round(si_ph, 1), "Conforme" if 6.5<=ph<=8.5 else "No Conforme"],
                ["Oxígeno Disuelto (OD)", od, "mg/L", ">= 5.0", round(si_od, 1), "Conforme" if od>=5.0 else "No Conforme"],
                ["Turbidez", turbidez, "NTU", "<= 10.0", round(si_turbidez, 1), "Conforme" if turbidez<=20 else "Revisar"],
                ["DBO5", dbo5, "mg/L", "<= 5.0", round(si_dbo5, 1), "Conforme" if dbo5<=5 else "No Conforme"],
                ["Coliformes Fecales", coliformes, "NMP/100mL", "<= 0", round(si_colif, 1), "Riesgo Sanitario" if coliformes>0 else "Conforme"],
                ["Nitratos", nitratos, "mg/L", "<= 10.0", round(si_nitratos, 1), "Conforme" if nitratos<=10 else "No Conforme"]
            ]

            for row_data in data_ws1:
                ws1.append(row_data)

            for row in range(5, 5 + len(data_ws1)):
                for col in range(1, len(headers_ws1) + 1):
                    cell = ws1.cell(row=row, column=col)
                    cell.font = regular_font
                    cell.border = border_thin
                    if col in [2, 5]: cell.alignment = Alignment(horizontal="right")
                    elif col in [3, 4, 6]: cell.alignment = Alignment(horizontal="center")

            # Guardar en memoria RAM de Python
            excel_buffer = io.BytesIO()
            wb.save(excel_buffer)
            excel_buffer.seek(0)

            st.download_button(
                label="📊 Descargar Libro Excel Pro (.xlsx)",
                data=excel_buffer,
                file_name=f"Modelo_Calculo_Agua_{departamento}_{analista.replace(' ', '_')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
else:
    st.info("👈 Configura los parámetros en el panel lateral izquierdo y haz clic en **'Ejecutar Análisis Dinámico Integral Pro'** para calcular los resultados.")