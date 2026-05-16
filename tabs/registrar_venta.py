import streamlit as st
import pandas as pd
from datetime import datetime

def renderizar(df_inventario, supabase, registrar_venta):
    st.header("🛒 Registrar Venta")

    disponibles = df_inventario[df_inventario["stock_actual"] > 0] if not df_inventario.empty else pd.DataFrame()

    if disponibles.empty:
        st.error("❌ No hay productos con stock disponible.")
    else:
        opciones_v = {
            f"{r['nombre_producto']} ({r['categoria']}) — Stock: {r['stock_actual']}": r["id"]
            for _, r in disponibles.iterrows()
        }
        label_v = st.selectbox("Producto vendido:", list(opciones_v.keys()))
        pid_v   = opciones_v[label_v]
        dp_v    = df_inventario[df_inventario["id"] == pid_v].iloc[0]

        cv1, cv2, cv3 = st.columns(3)
        cv1.metric("📦 Stock Disponible",  dp_v["stock_actual"])
        cv2.metric("💰 Precio de Venta",   f"Q{dp_v['precio']:.2f}")
        cv3.metric("📈 Margen Ganancia",   f"{dp_v['margen_ganancia']}%")

        cantidad_v = st.number_input("Cantidad a vender:", min_value=1,
                                     max_value=int(dp_v["stock_actual"]), value=1)

        total_v    = dp_v["precio"]         * cantidad_v
        costo_v    = dp_v["precio_compra"]  * cantidad_v
        ganancia_v = (dp_v["precio"] - dp_v["precio_compra"]) * cantidad_v

        cr1, cr2, cr3 = st.columns(3)
        cr1.metric("💵 Total Venta",           f"Q{total_v:.2f}")
        cr2.metric("🔄 Recupera a Billetera",  f"Q{costo_v:.2f}",
                   help="El costo de compra vuelve a la billetera para poder reponer")
        cr3.metric("🎯 Tu Ganancia",           f"Q{ganancia_v:.2f}",
                   help="Diferencia venta–costo. Es tuya, no entra a la billetera.")

        if st.button("✅ Confirmar Venta", type="primary"):
            with st.spinner("Registrando venta..."):
                ok_v, msg_v = registrar_venta(pid_v, cantidad_v)
            if ok_v:
                st.success(msg_v)
                st.balloons()
                st.cache_data.clear()
                st.rerun()
            else:
                st.error(msg_v)

    # Historial de ventas recientes
    st.divider()
    st.markdown("### 📜 Últimas Ventas Registradas")
    try:
        hist_v = (
            supabase.table("historial_ventas")
            .select("cantidad_vendida, fecha_venta, inventario(nombre_producto), usuarios(nombre)")
            .order("fecha_venta", desc=True).limit(15).execute()
        )
        if hist_v.data:
            df_hv = pd.DataFrame([{
                "Producto":  r["inventario"]["nombre_producto"] if r.get("inventario") else "Desconocido",
                "Cantidad":  r["cantidad_vendida"],
                "Vendedor":  r["usuarios"]["nombre"] if r.get("usuarios") else "—",
                "Fecha":     pd.to_datetime(r["fecha_venta"]).strftime("%d/%m/%Y %H:%M")
            } for r in hist_v.data])
            st.dataframe(df_hv, use_container_width=True, hide_index=True)
        else:
            st.info("No hay ventas registradas aún.")
    except Exception as e:
        st.warning(f"No se pudo cargar el historial: {e}")