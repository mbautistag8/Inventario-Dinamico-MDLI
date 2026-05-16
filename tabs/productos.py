import streamlit as st
import pandas as pd

def renderizar(df_inventario, agregar_producto, editar_producto, eliminar_producto):
    st.header("📦 Gestión y CRUD de Productos")
    st.markdown("Administra de manera especializada las altas, bajas, búsquedas y modificaciones de tu inventario.")

    # Dividimos el CRUD en 3 sub-pestañas limpias
    tab_ver, tab_añadir, tab_eliminar = st.tabs([
        "🔍 Buscar y Editar", 
        "✨ Añadir Nuevo Producto", 
        "🗑️ Dar de Baja (Eliminar)"
    ])

    # ────────────────────────────────────────────────────────
    # PESTAÑA 1: VER, BUSCAR Y EDITAR
    # ────────────────────────────────────────────────────────
    with tab_ver:
        st.markdown("### 📋 Catálogo Completo y Modificaciones")
        
        if df_inventario.empty:
            st.info("El inventario está vacío.")
        else:
            # Buscador en tiempo real
            busqueda = st.text_input("🔍 Buscar por nombre de producto:", placeholder="Ej: Tortrix, Coca Cola...")
            
            # Filtrado de Pandas
            df_filtrado = df_inventario.copy()
            if busqueda:
                df_filtrado = df_filtrado[df_filtrado["nombre_producto"].str.contains(busqueda, case=False, na=False)]

            # --- COMPONENTE CON SCROLL INTERNO (CSS NATIVO) ---
            # Forzamos un contenedor con altura máxima de 300px y scroll vertical automático
            st.markdown("""
            <style>
            .contenedor-scroll {
                max-height: 300px;
                overflow-y: auto;
                border: 1px solid #4a5568;
                border-radius: 6px;
                padding: 10px;
                background-color: #1a1a2e;
            }
            </style>
            """, unsafe_allow_html=True)

            st.markdown('<div class="contenedor-scroll">', unsafe_allow_html=True)
            # Mostramos un dataframe estilizado y estático dentro del scroll
            st.dataframe(
                df_filtrado[["id", "nombre_producto", "categoria", "stock_actual", "stock_minimo", "precio", "precio_compra", "estado"]].rename(columns={
                    "id": "ID", "nombre_producto": "Producto", "categoria": "Categoría", 
                    "stock_actual": "Stock", "stock_minimo": "Mínimo", "precio": "P. Venta (Q)", "precio_compra": "P. Compra (Q)", "estado": "Estado"
                }),
                use_container_width=True, hide_index=True
            )
            st.markdown('</div>', unsafe_allow_html=True)
            st.caption(f"Mostrando {len(df_filtrado)} productos filtrados.")

            st.divider()

            # --- SECCIÓN EDITAR UN CAMPO ---
            st.markdown("#### ⚙️ Modificar Atributos de un Producto")
            
            # Selector del producto a editar basado en el filtro
            opciones_edit = {f"{r['nombre_producto']} (ID: {r['id']})": r for _, r in df_filtrado.iterrows()}
            if opciones_edit:
                seleccionado = st.selectbox("Selecciona el producto que deseas editar:", list(opciones_edit.keys()))
                prod_data = opciones_edit[seleccionado]

                # Formulario para cambiar un campo o campos específicos
                with st.form("form_editar_producto"):
                    ce1, ce2, ce3 = st.columns(3)
                    with ce1:
                        nuevo_nom = st.text_input("Nombre del Producto:", value=prod_data["nombre_producto"])
                        nueva_cat = st.text_input("Categoría:", value=prod_data["categoria"])
                    with ce2:
                        nuevo_stock = st.number_input("Stock Actual:", min_value=0, value=int(prod_data["stock_actual"]))
                        nuevo_min = st.number_input("Stock Mínimo:", min_value=0, value=int(prod_data["stock_minimo"]))
                    with ce3:
                        nuevo_p_venta = st.number_input("Precio Venta (Q):", min_value=0.01, value=float(prod_data["precio"]), format="%.2f")
                        nuevo_p_compra = st.number_input("Precio Compra/Costo (Q):", min_value=0.01, value=float(prod_data["precio_compra"]), format="%.2f")

                    if st.form_submit_button("💾 Guardar Cambios Realizados", use_container_width=True, type="primary"):
                        # Mapeamos los datos modificados para enviarlos a Supabase
                        payload = {
                            "nombre_producto": nuevo_nom,
                            "categoria": nueva_cat,
                            "stock_actual": nuevo_stock,
                            "stock_minimo": nuevo_min,
                            "precio": nuevo_p_venta,
                            "precio_compra": nuevo_p_compra
                        }
                        with st.spinner("Actualizando base de datos..."):
                            ok, msg = editar_producto(int(prod_data["id"]), payload)
                        if ok:
                            st.success(msg)
                            st.cache_data.clear()
                            st.rerun()
                        else:
                            st.error(msg)
            else:
                st.warning("No hay productos que coincidan con la búsqueda para poder editarlos.")

    # ────────────────────────────────────────────────────────
    # PESTAÑA 2: AÑADIR NUEVO PRODUCTO
    # ────────────────────────────────────────────────────────
    with tab_añadir:
        st.markdown("### ➕ Registrar Nueva Mercadería en Catálogo")
        with st.form("form_alta_producto"):
            ca1, ca2 = st.columns(2)
            with ca1:
                nom_p = st.text_input("Nombre Comercial del Producto:", placeholder="Ej: Pepsi 500ml vidrio")
                cat_p = st.selectbox("Categoría de Tienda:", ["Abarroteria", "Bebidas", "Snacks", "Lácteos", "Limpieza", "Otros"])
                stock_p = st.number_input("Inventario Inicial Físico (Stock):", min_value=0, value=10, step=1)
            with ca2:
                min_p = st.number_input("Alerta de Stock Mínimo:", min_value=1, value=5, step=1)
                compra_p = st.number_input("Costo de Adquisición (Precio Proveedor Q):", min_value=0.01, value=1.00, format="%.2f")
                venta_p = st.number_input("Precio de Venta al Público (Q):", min_value=0.01, value=1.50, format="%.2f")

            st.markdown("<br>", unsafe_allow_html=True)
            if st.form_submit_button("🚀 Insertar Producto al Sistema", use_container_width=True):
                if not nom_p.strip():
                    st.error("❌ El nombre del producto es obligatorio.")
                elif compra_p >= venta_p:
                    st.warning("⚠️ ¡Atención! El precio de venta debería ser mayor al costo de compra para no generar pérdidas.")
                else:
                    with st.spinner("Guardando en Supabase..."):
                        ok, msg = agregar_producto(nom_p, cat_p, stock_p, min_p, venta_p, compra_p)
                    if ok:
                        st.success(msg)
                        st.cache_data.clear()
                        st.rerun()
                    else:
                        st.error(msg)

    # ────────────────────────────────────────────────────────
    # PESTAÑA 3: BORRAR UN PRODUCTO
    # ────────────────────────────────────────────────────────
    with tab_eliminar:
        st.markdown("### 🗑️ Zona de Bajas de Inventario")
        st.warning("❗ **Cuidado:** Borrar un producto lo eliminará permanentemente de la base de datos de la tienda.")
        
        if not df_inventario.empty:
            opciones_del = {f"{r['nombre_producto']} (ID: {r['id']})": r for _, r in df_inventario.iterrows()}
            seleccionado_del = st.selectbox("Selecciona el producto que deseas ELIMINAR por completo:", list(opciones_del.keys()))
            prod_del = opciones_del[seleccionado_del]

            st.error(f"¿Estás seguro de que deseas eliminar permanentemente: **{prod_del['nombre_producto']}**?")
            
            # Checkbox de confirmación obligatoria para evitar clicks accidentales
            confirmacion = st.checkbox("Sí, confirmo que deseo borrar este producto y entiendo que no se puede revertir.")
            
            if st.button("❌ Eliminar Producto Definitivamente", type="primary", use_container_width=True):
                if confirmacion:
                    with st.spinner("Borrando registro..."):
                        ok, msg = eliminar_producto(int(prod_del["id"]), prod_del["nombre_producto"])
                    if ok:
                        st.success(msg)
                        st.cache_data.clear()
                        st.rerun()
                    else:
                        st.error(msg)
                else:
                    st.warning("⚠️ Debes marcar la casilla de confirmación obligatoria antes de proceder.")
        else:
            st.info("No hay productos disponibles para dar de baja.")