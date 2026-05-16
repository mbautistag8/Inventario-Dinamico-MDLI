import streamlit as st
import streamlit.components.v1 as components
from dotenv import load_dotenv
import os

# ============================================================
# 1. CONFIGURACIÓN INICIAL DE STREAMLIT
# ============================================================
st.set_page_config(
    page_title="Inventario Dinámico",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded"
)

load_dotenv()

from servicios import login_usuario, logout_usuario, obtener_inventario, obtener_billetera

# ============================================================
# 2. CONTROL DE SESIÓN Y AUTENTICACIÓN
# ============================================================
if "autenticado" not in st.session_state:
    st.session_state["autenticado"] = False

def mostrar_pantalla_login():
    st.markdown("""
    <style>
        [data-testid="stSidebar"] { display: none; }
        .login-titulo    { text-align:center; color:#e94560; font-size:1.8rem; font-weight:700; }
        .login-subtitulo { text-align:center; color:#a8b2d8; font-size:0.9rem; margin-bottom:24px; }
    </style>
    """, unsafe_allow_html=True)

    _, col, _ = st.columns([1, 1.4, 1])
    with col:
        st.markdown('<div class="login-titulo">📦 Inventario Dinámico</div>', unsafe_allow_html=True)
        st.markdown('<div class="login-subtitulo">Sistema de gestión con IA predictiva<br>Acceso restringido</div>', unsafe_allow_html=True)

        with st.form("form_login"):
            usuario_in    = st.text_input("👤 Usuario",     placeholder="Tu usuario")
            contrasena_in = st.text_input("🔒 Contraseña", placeholder="Tu contraseña", type="password")
            enviado       = st.form_submit_button("Ingresar →", use_container_width=True)

        if enviado:
            if not usuario_in or not contrasena_in:
                st.warning("⚠️ Completa ambos campos.")
            else:
                with st.spinner("Verificando credenciales..."):
                    exito, mensaje, datos = login_usuario(usuario_in, contrasena_in)

                if exito:
                    st.session_state["autenticado"]    = True
                    st.session_state["usuario_activo"] = datos["usuario"]
                    st.session_state["usuario_nombre"] = datos["nombre"]
                    st.session_state["usuario_id"]     = datos["id"]
                    st.session_state["usuario_rol"]    = datos["rol"]
                    st.session_state["usuario_token"]  = datos["token"]
                    st.rerun()
                else:
                    st.error(f"❌ {mensaje}")
        st.caption("🔐 Proyecto de Investigación Universitaria · Acceso privado")

if not st.session_state["autenticado"]:
    mostrar_pantalla_login()
    st.stop()

# ============================================================
# 3. DETECTOR DE CONEXIÓN A INTERNET
# ============================================================
def mostrar_detector_conexion():
    components.html("""
    <style>
        #banner-sin-conexion {
            display: none; position: fixed; top: 0; left: 0; right: 0;
            background: #c0392b; color: white; text-align: center; padding: 10px;
            font-family: 'IBM Plex Sans', sans-serif; font-size: 0.95rem; font-weight: 600;
            z-index: 9999; box-shadow: 0 2px 8px rgba(0,0,0,0.4); animation: fadeIn 0.3s ease;
        }
        #banner-con-conexion {
            display: none; position: fixed; top: 0; left: 0; right: 0;
            background: #27ae60; color: white; text-align: center; padding: 10px;
            font-family: 'IBM Plex Sans', sans-serif; font-size: 0.95rem; font-weight: 600;
            z-index: 9999; box-shadow: 0 2px 8px rgba(0,0,0,0.4);
        }
        @keyframes fadeIn { from { opacity:0; } to { opacity:1; } }
    </style>
    <div id="banner-sin-conexion">⚠️ Sin conexión a internet — Algunas funciones no están disponibles</div>
    <div id="banner-con-conexion">✅ Conexión restaurada</div>
    <script>
        const bOff = document.getElementById("banner-sin-conexion");
        const bOn  = document.getElementById("banner-con-conexion");
        function mostrarSinConexion() { bOff.style.display = "block"; bOn.style.display = "none"; }
        function mostrarConexionRestaurada() {
            bOff.style.display = "none"; bOn.style.display = "block";
            setTimeout(() => { bOn.style.display = "none"; }, 3000);
        }
        if (!navigator.onLine) { mostrarSinConexion(); }
        window.addEventListener("offline", mostrarSinConexion);
        window.addEventListener("online",  mostrarConexionRestaurada);
    </script>
    """, height=0)

mostrar_detector_conexion()

# ============================================================
# 4. HOJAS DE ESTILOS CSS GLOBAL
# ============================================================
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@300;400;600;700&display=swap');
html, body, [class*="css"] { font-family: 'IBM Plex Sans', sans-serif; }

.sidebar-title {
    font-size:1.3rem; font-weight:700; color:#e94560;
    border-bottom:2px solid #e94560; padding-bottom:8px; margin-bottom:12px;
}
.alerta-critica {
    background:#ff000012; border-left:4px solid #ff4444;
    padding:10px 15px; border-radius:0 8px 8px 0; margin:5px 0;
}
.alerta-baja {
    background:#ffa50012; border-left:4px solid #ffa500;
    padding:10px 15px; border-radius:0 8px 8px 0; margin:5px 0;
}
.saldo-card {
    background:linear-gradient(135deg,#1a1a2e,#16213e);
    border:2px solid #e94560; border-radius:16px;
    padding:28px; text-align:center; margin-bottom:20px;
}
.saldo-card h1 { color:#e94560; font-size:2.8rem; margin:8px 0; }
.saldo-card p  { color:#a8b2d8; margin:0; font-size:0.85rem; }
</style>
""", unsafe_allow_html=True)

# ============================================================
# 5. IMPORTACIÓN DE VISTAS Y SERVICIOS MODULARIZADOS
# ============================================================
from tabs import (
    vista_general,
    registrar_venta,
    registrar_compra,
    productos,
    finanzas,
    prediccion_ia,
    chatbot_ia
)

from servicios import (
    supabase,
    registrar_venta as servicio_registrar_venta,
    registrar_compra as servicio_registrar_compra,
    obtener_historial_compras,
    agregar_producto,
    editar_producto,
    eliminar_producto,
    inicializar_billetera,
    abonar_billetera,
    obtener_movimientos,
    cobrar_ganancia,
    predecir_agotamiento,
    chatear
)

df_inventario  = obtener_inventario()
billetera_info = obtener_billetera()

# ============================================================
# 6. RENDERIZADO DE BARRA LATERAL (SIDEBAR)
# ============================================================
with st.sidebar:
    st.markdown('<div class="sidebar-title">📦 Inventario Dinámico</div>', unsafe_allow_html=True)
    st.markdown(f"👤 **{st.session_state.get('usuario_nombre', 'Usuario')}**")
    st.caption(f"@{st.session_state.get('usuario_activo', '')} · {st.session_state.get('usuario_rol', '').capitalize()}")

    if st.button("🚪 Cerrar Sesión", use_container_width=True):
        logout_usuario()
        st.rerun()

    st.markdown("---")
    if not df_inventario.empty:
        st.metric("📦 Productos",  len(df_inventario))
        st.metric("💰 Billetera",  f"Q{billetera_info.get('saldo', 0):,.2f}")
        c1, c2 = st.columns(2)
        c1.metric("🔴 Agotados", len(df_inventario[df_inventario["estado"] == "🔴 Agotado"]))
        c2.metric("🟡 Bajos",    len(df_inventario[df_inventario["estado"] == "🟡 Stock Bajo"]))

    st.markdown("---")
    if st.button("🔄 Actualizar Datos", use_container_width=True):
        st.cache_data.clear()
        st.rerun()
    st.caption("💡 Investigación Universitaria · Guatemala 2026")

# ============================================================
# 7. ENRUTADOR PRINCIPAL DE PESTAÑAS
# ============================================================
st.title("📦 Sistema de Inventario Dinámico")
st.markdown("Gestión inteligente de stock para abarroterías y librerías")
st.divider()

tabs = st.tabs([
    "📊 Vista General",
    "🛒 Registrar Venta",
    "📦 Registrar Compra",
    "📦 Productos (CRUD)",
    "💰 Finanzas",
    "🤖 Predicción IA",
    "💬 Asistente IA"
])

with tabs[0]:
    vista_general.renderizar(df_inventario, billetera_info)

with tabs[1]:
    registrar_venta.renderizar(df_inventario, supabase, servicio_registrar_venta)

with tabs[2]:
    registrar_compra.renderizar(df_inventario, billetera_info, servicio_registrar_compra, obtener_historial_compras)

with tabs[3]:
    productos.renderizar(df_inventario, agregar_producto, editar_producto, eliminar_producto)

with tabs[4]:
    finanzas.renderizar(df_inventario, billetera_info, inicializar_billetera, abonar_billetera, obtener_movimientos, cobrar_ganancia)

with tabs[5]:
    prediccion_ia.renderizar(df_inventario, predecir_agotamiento)

with tabs[6]:
    chatbot_ia.renderizar(chatear)