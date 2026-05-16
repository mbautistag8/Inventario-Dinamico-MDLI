import streamlit as st
import pandas as pd

def renderizar(df_inventario, billetera_info, registrar_compra, obtener_historial_compras):
    st.header("📦 Registrar Compra de Reabastecimiento")
    st.markdown("Cuando compras productos para reponer tu inventario, regístralos aquí. El costo se descuenta automáticamente de tu billetera.")

    saldo_c = billetera_info.get("saldo", 0)
    st.info(f"💰 Saldo disponible en billetera: **Q{saldo_c:,.2f}**")

    if df_inventario.empty:
        st.warning("No hay productos registrados.")
    else:
        opciones_c = {
            f"{r['nombre_producto']} ({r['categoria']}) — Stock actual: {r['stock_actual']}": r["id"]
            for _, r in df_inventario.iterrows()
        }
        label_c = st.selectbox("Producto a reabastecer:", list(opciones_c.keys()), key="sel_compra")
        pid_c   = opciones_c[label_c]
        dp_c    = df_inventario[df_inventario["id"] == pid_c].iloc[0]

        cc1, cc2 = st.columns(2)
        with cc1:
            cantidad_c = st.number_input("Cantidad a comprar:", min_value=1, value=10, step=1)
        with cc2:
            precio_sug = float(dp_c["precio_compra"]) if dp_c["precio_compra"] > 0 else 1.0
            precio_c   = st.number_input("Precio unitario de compra (Q):",
                                         min_value=0.01, value=precio_sug,
                                         step=0.25, format="%.2f")

        proveedor_c = st.text_input("Proveedor (opcional):", placeholder="Ej: Distribuidora XYZ")
        notas_c     = st.text_area("Notas (opcional):", height=70,
                                   placeholder="Observaciones sobre esta compra")

        costo_total_c   = cantidad_c * precio_c
        nuevo_stock_c   = dp_c["stock_actual"] + cantidad_c
        margen_nuevo_c  = round((dp_c["precio"] - precio_c) / dp_c["precio"] * 100, 1) \
                          if dp_c["precio"] > 0 else 0
        saldo_tras_c    = max(0, saldo_c - costo_total_c)

        st.markdown("#### 📊 Resumen de la Compra")
        rs1, rs2, rs3, rs4 = st.columns(4)
        rs1.metric("💸 Costo Total",        f"Q{costo_total_c:,.2f}")
        rs2.metric("📦 Stock Resultante",   nuevo_stock_c)
        rs3.metric("📈 Margen con este precio", f"{margen_nuevo_c}%")
        rs4.metric("💰 Saldo tras compra",  f"Q{saldo_tras_c:,.2f}",
                   delta=f"-Q{costo_total_c:,.2f}", delta_color="inverse")

        if costo_total_c > saldo_c:
            st.warning(f"⚠️ El costo (Q{costo_total_c:,.2f}) supera el saldo (Q{saldo_c:,.2f}). Agrega capital en la pestaña **Finanzas**.")

        if st.button("✅ Confirmar Compra", type="primary"):
            with st.spinner("Registrando compra..."):
                ok_c, msg_c = registrar_compra(pid_c, cantidad_c, precio_c, proveedor_c, notas_c)
            if ok_c:
                st.success(msg_c)
                st.cache_data.clear()
                st.rerun()
            else:
                st.error(msg_c)

    # Historial de compras
    st.divider()
    st.markdown("### 📋 Historial de Compras")
    df_hc = obtener_historial_compras(20)
    if not df_hc.empty:
        st.dataframe(df_hc, use_container_width=True, hide_index=True)
    else:
        st.info("No hay compras registradas aún.")