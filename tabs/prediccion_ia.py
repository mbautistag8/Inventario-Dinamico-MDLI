import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px  # Agregada la importación faltante para el gráfico de barras global

def renderizar(df_inventario, predecir_agotamiento):
    st.header("🤖 Predicción de Agotamiento con IA")
    st.markdown("Usa **Regresión Lineal** sobre el historial de ventas para predecir cuándo se agotará cada producto.")

    if df_inventario.empty:
        st.warning("No hay productos para analizar.")
    else:
        opciones_p = {
            f"{r['nombre_producto']} — Stock: {r['stock_actual']} uds": r["id"]
            for _, r in df_inventario.iterrows()
        }
        label_p = st.selectbox("Producto a analizar:", list(opciones_p.keys()), key="sel_pred")
        pid_p   = opciones_p[label_p]
        dp_p    = df_inventario[df_inventario["id"] == pid_p].iloc[0]

        if st.button("🚀 Ejecutar Predicción", type="primary"):
            with st.spinner("Entrenando modelo de regresión lineal..."):
                res = predecir_agotamiento(pid_p, int(dp_p["stock_actual"]))

            if not res["exito"]:
                st.warning(f"⚠️ {res['mensaje']}")
                st.info("💡 Registra al menos 3 ventas de este producto para poder predecir.")
            else:
                dias      = res["dias_hasta_agotamiento"]
                color_urg = "🔴" if dias < 7 else ("🟡" if dias < 14 else "🟢")

                pc1, pc2, pc3, pc4 = st.columns(4)
                pc1.metric("⏳ Días hasta Agotarse",  f"{color_urg} {dias} días")
                pc2.metric("📅 Fecha Estimada",       res["fecha_agotamiento"].strftime("%d/%m/%Y"))
                pc3.metric("📊 Ventas/Día",          f"{res['velocidad_promedio']} uds")
                pc4.metric("🎯 Confianza R²",         f"{res['r2_score']*100:.1f}%",
                           help="Qué tan bien el modelo explica el patrón de ventas. Más alto = más fiable.")

                # Interpretación del R²
                if res["r2_score"] >= 0.8:
                    st.success("✅ Alta confianza: las ventas son bastante regulares.")
                elif res["r2_score"] >= 0.5:
                    st.info("ℹ️ Confianza media: las ventas tienen algo de irregularidad.")
                else:
                    st.warning("⚠️ Baja confianza: las ventas son muy irregulares. Toma la predicción como referencia aproximada.")

                # Gráfico de proyección
                fig_pr = go.Figure()
                fig_pr.add_trace(go.Scatter(
                    x=[str(f) for f in res["fechas_futuras"]],
                    y=res["proyeccion_stock"],
                    mode="lines+markers", name="Stock Proyectado",
                    line=dict(color="#e94560", width=3),
                    fill="tozeroy", fillcolor="rgba(233,69,96,0.1)"
                ))
                fig_pr.add_hline(y=dp_p["stock_minimo"], line_dash="dash", line_color="orange",
                                 annotation_text=f"Stock Mínimo ({dp_p['stock_minimo']} uds)")
                fig_pr.add_hline(y=0, line_dash="dot", line_color="red",
                                 annotation_text="Agotamiento")
                fig_pr.update_layout(
                    xaxis_title="Fecha", yaxis_title="Unidades en Stock",
                    paper_bgcolor="rgba(0,0,0,0)", hovermode="x unified"
                )
                st.plotly_chart(fig_pr, use_container_width=True)

                # Datos usados por el modelo
                st.markdown("### 📋 Ventas Históricas Usadas por el Modelo")
                df_vd = res["ventas_diarias"].copy()
                df_vd["fecha"] = df_vd["fecha"].astype(str)
                st.dataframe(
                    df_vd[["fecha","cantidad_vendida"]].rename(
                        columns={"fecha":"Fecha","cantidad_vendida":"Unidades Vendidas"}
                    ),
                    use_container_width=True, hide_index=True
                )
                st.caption(f"Modelo entrenado con {res['total_registros']} registros de los últimos 30 días.")

        # Análisis global de todos los productos
        st.divider()
        st.markdown("### 🔮 Análisis Global del Inventario")
        if st.button("📊 Analizar Todos los Productos"):
            resultados_g = []
            barra_g = st.progress(0, text="Analizando productos...")
            total_g = len(df_inventario)

            for i, (_, p) in enumerate(df_inventario.iterrows()):
                r = predecir_agotamiento(p["id"], int(p["stock_actual"]))
                if r["exito"]:
                    resultados_g.append({
                        "Producto":            p["nombre_producto"],
                        "Categoría":           p["categoria"],
                        "Stock Actual":        p["stock_actual"],
                        "Días hasta Agotarse": r["dias_hasta_agotamiento"],
                        "Fecha Agotamiento":   str(r["fecha_agotamiento"]),
                        "Ventas/Día":          r["velocidad_promedio"],
                        "Confianza R²":        f"{r['r2_score']*100:.0f}%"
                    })
                barra_g.progress((i+1)/total_g, text=f"Analizando: {p['nombre_producto']}")
            barra_g.empty()

            if resultados_g:
                df_g = pd.DataFrame(resultados_g).sort_values("Días hasta Agotarse")
                st.dataframe(df_g, use_container_width=True, hide_index=True)

                fig_g = px.bar(
                    df_g, x="Producto", y="Días hasta Agotarse", color="Categoría",
                    color_discrete_sequence=["#e94560","#0f3460"],
                    title="Días de Stock Restante por Producto"
                )
                fig_g.add_hline(y=7, line_dash="dash", line_color="red",
                                annotation_text="⚠️ Zona de alerta (< 7 días)")
                fig_g.update_layout(paper_bgcolor="rgba(0,0,0,0)")
                st.plotly_chart(fig_g, use_container_width=True)
            else:
                st.warning("Ningún producto tiene suficiente historial de ventas para predecir. Registra más ventas primero.")