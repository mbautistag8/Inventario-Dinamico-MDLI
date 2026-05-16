import streamlit as st
import pandas as pd
import plotly.express as px

def renderizar(df_inventario, billetera_actual, inicializar_billetera, abonar_billetera, obtener_movimientos, cobrar_ganancia):
    st.header("💰 Finanzas y Billetera Virtual")
    st.markdown("""
    La billetera guarda el **capital para reabastecer**. Cuando vendes, el costo del producto
    vuelve automáticamente. Tu ganancia (la diferencia entre precio de venta y costo) es tuya
    y se acumula en el sistema de forma independiente hasta que decidas cobrarla.
    """)

    # ── Sin billetera: formulario de inicialización ──
    if billetera_actual["id"] is None:
        st.warning("⚠️ La billetera aún no ha sido configurada.")
        st.markdown("### 🚀 Configurar Capital Inicial")
        st.markdown("Ingresa el dinero que tienes hoy disponible para reinvertir en productos.")

        with st.form("form_init_billetera"):
            capital_ini = st.number_input("Capital inicial (Q):", min_value=0.01,
                                          value=500.00, step=50.00, format="%.2f")
            if st.form_submit_button("💰 Inicializar Billetera", use_container_width=True):
                ok_bi, msg_bi = inicializar_billetera(capital_ini)
                if ok_bi:
                    st.success(msg_bi)
                    st.cache_data.clear()
                    st.rerun()
                else:
                    st.error(msg_bi)

    # ── Con billetera activa ──
    else:
        saldo_f = billetera_actual["saldo"]
        ganancia_f = billetera_actual.get("ganancia_acumulada", 0.00)
        fecha_u = str(billetera_actual.get("ultima_actualizacion", ""))[:10]

        # Tarjeta de saldo
        st.markdown(f"""
        <div class="saldo-card" style="background-color: #1a1a2e; padding: 20px; border-radius: 10px; border-left: 5px solid #e94560; margin-bottom: 20px;">
            <p style="margin: 0; font-size: 0.9rem; color: #8c8c8c; font-weight: bold;">SALDO DISPONIBLE PARA REABASTECER</p>
            <h1 style="margin: 5px 0; color: #ffffff; font-size: 2.5rem;">Q{saldo_f:,.2f}</h1>
            <p style="margin: 0; font-size: 0.8rem; color: #5c5c5c;">Última actualización: {fecha_u}</p>
        </div>
        """, unsafe_allow_html=True)

        # Análisis de capacidad y métricas
        if not df_inventario.empty:
            df_bajos_f    = df_inventario[df_inventario["estado"] != "🟢 OK"]
            costo_reponer = (
                (df_bajos_f["stock_minimo"] - df_bajos_f["stock_actual"]).clip(lower=0)
                * df_bajos_f["precio_compra"]
            ).sum()

            fa1, fa2, fa3, fa4 = st.columns(4)
            fa1.metric("⚠️ Costo Reponer Alertas", f"Q{costo_reponer:,.2f}")
            alcanza = saldo_f >= costo_reponer
            fa2.metric("✅ ¿Alcanza el saldo?",
                       "Sí ✓" if alcanza else "No ✗",
                       delta=f"Q{saldo_f - costo_reponer:,.2f}",
                       delta_color="normal" if alcanza else "inverse")
            fa3.metric("📦 Productos en Alerta", len(df_bajos_f))
            # Nueva métrica en display para la ganancia acumulada
            fa4.metric("📈 Ganancia Acumulada", f"Q{ganancia_f:,.2f}", delta="Disponible", delta_color="inverse")

        st.divider()

        # Operaciones de caja: Dividido en 2 secciones paralelas
        c_op1, c_op2 = st.columns([5, 4])

        with c_op1:
            st.markdown("### ➕ Agregar Capital a la Billetera")
            st.markdown("Si decides reinvertir dinero extra o tus ganancias para reposición, agrégalo aquí:")
            
            with st.form("form_abono"):
                fab1, fab2 = st.columns(2)
                with fab1:
                    monto_ab = st.number_input("Monto a agregar (Q):", min_value=0.01,
                                               value=100.00, step=50.00, format="%.2f")
                with fab2:
                    nota_ab  = st.text_input("Nota (opcional):", placeholder="Ej: Abono de ganancias cobradas")
                
                if st.form_submit_button("💰 Agregar a Billetera", use_container_width=True):
                    ok_ab, msg_ab = abonar_billetera(monto_ab, nota_ab)
                    if ok_ab:
                        st.success(msg_ab)
                        st.cache_data.clear()
                        st.rerun()
                    else:
                        st.error(msg_ab)

        with c_op2:
            st.markdown("### 💸 Retirar Utilidades")
            st.info("ℹ️ **Cobrar Ganancia:** Esta acción se realizará para indicarle al sistema que el usuario ya cobró su ganancia de las ventas en físico. Ya después será decisión del usuario cuánto de esa ganancia o si quiere toda meterla manualmente de nuevo a la billetera.")
            
            st.markdown("<br>", unsafe_allow_html=True) # Espaciador visual para alinear el botón
            if st.button("💵 Cobrar Ganancia Acumulada", use_container_width=True, type="primary"):
                ok_cg, msg_cg = cobrar_ganancia()
                if ok_cg:
                    st.success(msg_cg)
                    st.cache_data.clear()
                    st.rerun()
                else:
                    st.warning(msg_cg)

        st.divider()

        # Historial de movimientos
        st.markdown("### 📜 Historial de Movimientos")
        df_mov = obtener_movimientos(30)

        if not df_mov.empty:
            iconos = {
                "ingreso_inicial": "🏁 Capital Inicial",
                "abono_manual":    "➕ Abono Manual",
                "venta":           "🛒 Recupero de Venta",
                "compra":          "📦 Compra Realizada"
            }
            df_mov["Tipo"]  = df_mov["tipo"].map(iconos)
            df_mov["Monto"] = df_mov["monto"].apply(
                lambda x: f"+Q{x:,.2f}" if x >= 0 else f"-Q{abs(x):,.2f}"
            )
            st.dataframe(
                df_mov[["Tipo","Monto","descripcion","saldo_despues","fecha"]].rename(columns={
                    "descripcion":"Descripción","saldo_despues":"Saldo Resultante (Q)","fecha":"Fecha"
                }),
                use_container_width=True, hide_index=True
            )

            # Gráfico de evolución del saldo
            df_graf = df_mov.sort_values("fecha")
            fig_ev  = px.area(
                df_graf, x="fecha", y="saldo_despues",
                title="Evolución del Saldo en Billetera",
                labels={"fecha":"Fecha","saldo_despues":"Saldo (Q)"},
                color_discrete_sequence=["#e94560"]
            )
            fig_ev.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig_ev, use_container_width=True)
        else:
            st.info("No hay movimientos registrados aún.")