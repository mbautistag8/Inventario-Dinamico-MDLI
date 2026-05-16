import streamlit as st
import pandas as pd
import plotly.express as px

def renderizar(df_inventario, billetera_info):
    st.header("📊 Vista General del Inventario")
    
    if df_inventario.empty:
        st.warning("No se encontraron productos en el inventario.")
        return

    # Cálculos de alertas y stock
    agotados = len(df_inventario[df_inventario["estado"] == "🔴 Agotado"])
    bajos = len(df_inventario[df_inventario["estado"] == "🟡 Stock Bajo"])
    
    df_alerta = df_inventario[df_inventario["estado"] != "🟢 OK"].copy()
    costo_reposicion = 0
    if not df_alerta.empty:
        df_alerta["necesita"] = (df_alerta["stock_minimo"] - df_alerta["stock_actual"]).clip(lower=0)
        costo_reposicion = (df_alerta["necesita"] * df_alerta["precio_compra"]).sum()
        
    saldo_billetera = billetera_info.get("saldo", 0.0)

    # Métricas Principales
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("📦 Total Productos", len(df_inventario))
    m2.metric("💰 Billetera Disponible", f"Q{saldo_billetera:,.2f}", 
              help="Capital disponible en el sistema para realizar compras de reabastecimiento.")
    m3.metric("🧾 Costo Reponer Alertas", f"Q{costo_reposicion:,.2f}", 
              help="Dinero necesario para llevar todos los productos con Stock Bajo o Agotados a su nivel mínimo.")
    m4.metric("🚨 Alertas Activas", agotados + bajos, delta=f"{agotados} agotados", delta_color="inverse")

    st.divider()

    # Gráficos
    g1, g2 = st.columns(2)
    with g1:
        st.subheader("Distribución de Stock por Categoría")
        fig_pie = px.pie(
            df_inventario, 
            values="stock_actual", 
            names="categoria",
            color_discrete_sequence=["#e94560", "#0f3460", "#1a1a2e", "#16213e"],
            hole=0.4
        )
        fig_pie.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_pie, use_container_width=True)

    with g2:
        st.subheader("Margen de Ganancia por Producto (%)")
        df_margen = df_inventario[df_inventario["precio_compra"] > 0].sort_values("margen_ganancia", ascending=True)
        if not df_margen.empty:
            fig_bar = px.bar(
                df_margen, 
                x="margen_ganancia", 
                y="nombre_producto", 
                orientation="h",
                color="margen_ganancia",
                color_continuous_scale=["#e94560", "#fdcb6e", "#00b894"],
                labels={"margen_ganancia": "Margen %", "nombre_producto": "Producto"}
            )
            fig_bar.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", showlegend=False)
            st.plotly_chart(fig_bar, use_container_width=True)
        else:
            st.info("No hay datos de precio de compra suficientes para calcular márgenes.")

    # Alertas de Stock Críticas
    if not df_alerta.empty:
        st.markdown("### ⚠️ Productos que requieren atención urgente")
        for _, fila in df_alerta.iterrows():
            unidades_faltantes = max(0, fila["stock_minimo"] - fila["stock_actual"])
            costo_item = unidades_faltantes * fila["precio_compra"]
            clase_css = "alerta-critica" if fila["estado"] == "🔴 Agotado" else "alerta-baja"
            
            st.markdown(f"""
            <div class="{clase_css}">
                <strong>{fila['estado']} {fila['nombre_producto']}</strong> ({fila['categoria']}) <br>
                Stock Actual: <code>{fila['stock_actual']}</code> / Mínimo Requerido: <code>{fila['stock_minimo']}</code> | 
                Faltan: <strong>{unidades_faltantes} uds.</strong> | Costo estimado de reposición: <strong>Q{costo_item:.2f}</strong>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.success("✅ ¡Excelente! Todos los productos están por encima del stock mínimo.")

    # Tabla Filtrable del Inventario
    st.markdown("### 📋 Listado Completo de Inventario")
    f1, f2 = st.columns(2)
    with f1:
        cat_filtro = st.selectbox("Filtrar por Categoría:", ["Todas"] + list(df_inventario["categoria"].unique()))
    with f2:
        est_filtro = st.selectbox("Filtrar por Estado:", ["Todos", "🟢 OK", "🟡 Stock Bajo", "🔴 Agotado"])

    df_mostrar = df_inventario.copy()
    if cat_filtro != "Todas":
        df_mostrar = df_mostrar[df_mostrar["categoria"] == cat_filtro]
    if est_filtro != "Todos":
        df_mostrar = df_mostrar[df_mostrar["estado"] == est_filtro]

    st.dataframe(
        df_mostrar[[
            "id", "nombre_producto", "categoria", "stock_actual", 
            "stock_minimo", "precio", "precio_compra", "margen_ganancia", "estado"
        ]].rename(columns={
            "id": "ID", "nombre_producto": "Producto", "categoria": "Categoría",
            "stock_actual": "Stock", "stock_minimo": "Mínimo", "precio": "Precio Venta",
            "precio_compra": "Precio Compra", "margen_ganancia": "Margen %", "estado": "Estado"
        }),
        use_container_width=True,
        hide_index=True
    )