import os
import pandas as pd
from datetime import datetime, timedelta
import streamlit as st
from supabase import create_client, Client
from sklearn.linear_model import LinearRegression
from groq import Groq

# ============================================================
# 1. CONEXIÓN A BASE DE DATOS (SUPABASE)
# ============================================================
@st.cache_resource
def _get_supabase_early() -> Client:
    url = os.getenv("SUPABASE_URL", "")
    key = os.getenv("SUPABASE_KEY", "")
    if not url or not key:
        st.error("❌ Faltan SUPABASE_URL o SUPABASE_KEY en el .env")
        st.stop()
    return create_client(url, key)

@st.cache_resource
def conectar_supabase() -> Client:
    url = os.getenv("SUPABASE_URL", "")
    key = os.getenv("SUPABASE_KEY", "")
    if not url or not key:
        st.error("❌ No se encontraron SUPABASE_URL o SUPABASE_KEY en el .env")
        st.stop()
    return create_client(url, key)

supabase: Client = conectar_supabase()

# ============================================================
# 2. CONTROL DE ACCESO Y AUTENTICACIÓN
# ============================================================
def login_usuario(usuario_input: str, contrasena_input: str) -> tuple[bool, str, dict]:
    try:
        sb = _get_supabase_early()
        resp = (
            sb.table("usuarios")
            .select("id, nombre, usuario, contrasena_hash, rol, token, activo")
            .eq("usuario", usuario_input.strip())
            .single()
            .execute()
        )
        datos = resp.data

        if not datos.get("activo", False):
            return False, "Esta cuenta está desactivada. Contacta al administrador.", {}

        if datos["contrasena_hash"] != contrasena_input:
            return False, "Usuario o contraseña incorrectos.", {}

        sb.table("usuarios").update({
            "ultimo_acceso": datetime.now().isoformat()
        }).eq("id", datos["id"]).execute()

        return True, f"Bienvenido, {datos['nombre']}.", datos

    except Exception as e:
        err = str(e)
        if "PGRST116" in err:
            return False, "Usuario o contraseña incorrectos.", {}
        return False, f"Error de conexión: {err}", {}

def logout_usuario():
    for key in ["autenticado", "usuario_activo", "usuario_id",
                "usuario_nombre", "usuario_rol", "usuario_token"]:
        st.session_state.pop(key, None)

# ============================================================
# 3. GESTIÓN FLUIDA DE INVENTARIO Y VENTAS
# ============================================================
def _estado_stock(fila) -> str:
    if fila["stock_actual"] == 0:
        return "🔴 Agotado"
    if fila["stock_actual"] <= fila["stock_minimo"]:
        return "🟡 Stock Bajo"
    return "🟢 OK"

@st.cache_data(ttl=30)
def obtener_inventario() -> pd.DataFrame:
    resp = supabase.table("inventario").select("*").order("categoria").execute()
    if not resp.data:
        return pd.DataFrame()

    df = pd.DataFrame(resp.data)
    df["estado"] = df.apply(_estado_stock, axis=1)
    df["margen_ganancia"] = df.apply(
        lambda r: round((r["precio"] - r["precio_compra"]) / r["precio"] * 100, 1)
        if r["precio"] > 0 else 0.0,
        axis=1
    )
    return df

@st.cache_data(ttl=30)
def obtener_historial_ventas(producto_id: int, dias: int = 30) -> pd.DataFrame:
    fecha_limite = (datetime.now() - timedelta(days=dias)).isoformat()
    resp = (
        supabase.table("historial_ventas")
        .select("cantidad_vendida, fecha_venta")
        .eq("producto_id", producto_id)
        .gte("fecha_venta", fecha_limite)
        .order("fecha_venta")
        .execute()
    )
    if not resp.data:
        return pd.DataFrame()
    df = pd.DataFrame(resp.data)
    df["fecha_venta"] = pd.to_datetime(df["fecha_venta"])
    return df

def registrar_venta(producto_id: int, cantidad: int) -> tuple[bool, str]:
    try:
        ver = (
            supabase.table("inventario")
            .select("stock_actual, nombre_producto, precio_compra, precio")
            .eq("id", producto_id).single().execute()
        )
        d = ver.data
        if cantidad > d["stock_actual"]:
            return False, f"⚠️ Solo hay {d['stock_actual']} unidades de '{d['nombre_producto']}'"

        nuevo_stock = d["stock_actual"] - cantidad

        supabase.table("inventario").update({
            "stock_actual": nuevo_stock,
            "fecha_ultimo_movimiento": datetime.now().isoformat()
        }).eq("id", producto_id).execute()

        supabase.table("historial_ventas").insert({
            "producto_id":      producto_id,
            "cantidad_vendida":  cantidad,
            "fecha_venta":      datetime.now().isoformat(),
            "usuario_id":       st.session_state.get("usuario_id")
        }).execute()

        costo_recuperado = d["precio_compra"] * cantidad
        precio_total_venta = d["precio"] * cantidad
        ganancia_neta = max(0.0, precio_total_venta - costo_recuperado)

        if precio_total_venta > 0:
            _mover_billetera(
                monto=costo_recuperado,
                tipo="venta",
                descripcion=f"Venta {cantidad} uds. '{d['nombre_producto']}' — costo recuperado",
                ganancia=ganancia_neta
            )

        return True, f"✅ Venta registrada. Stock restante de '{d['nombre_producto']}': {nuevo_stock} uds."

    except Exception as e:
        return False, f"❌ Error al registrar venta: {e}"

# ============================================================
# 4. CAPA FINANCIERA Y BILLETERA VIRTUAL
# ============================================================
def obtener_billetera() -> dict:
    try:
        resp = supabase.table("billetera").select("*").limit(1).execute()
        if resp.data:
            billetera = resp.data[0]
            if "ganancia_acumulada" not in billetera or billetera["ganancia_acumulada"] is None:
                billetera["ganancia_acumulada"] = 0.0
            return billetera
        return {"id": None, "saldo": 0.0, "ganancia_acumulada": 0.0}
    except Exception:
        return {"id": None, "saldo": 0.0, "ganancia_acumulada": 0.0}

def _mover_billetera(monto: float, tipo: str, descripcion: str, ganancia: float = 0.0) -> bool:
    try:
        billetera = obtener_billetera()
        if billetera["id"] is None:
            return False

        nuevo_saldo = max(0.0, billetera["saldo"] + monto)
        nueva_ganancia_acumulada = max(0.0, float(billetera.get("ganancia_acumulada", 0.0)) + ganancia)

        supabase.table("billetera").update({
            "saldo": nuevo_saldo,
            "ganancia_acumulada": nueva_ganancia_acumulada,
            "ultima_actualizacion": datetime.now().isoformat()
        }).eq("id", billetera["id"]).execute()

        supabase.table("movimientos_billetera").insert({
            "tipo":         tipo,
            "monto":        monto,
            "descripcion":  descripcion,
            "saldo_despues": nuevo_saldo,
            "fecha":        datetime.now().isoformat()
        }).execute()

        return True
    except Exception:
        return False

def inicializar_billetera(monto_inicial: float) -> tuple[bool, str]:
    try:
        if obtener_billetera()["id"] is not None:
            return False, "La billetera ya fue inicializada."

        supabase.table("billetera").insert({
            "saldo": monto_inicial,
            "ganancia_acumulada": 0.00, 
            "ultima_actualizacion": datetime.now().isoformat()
        }).execute()

        supabase.table("movimientos_billetera").insert({
            "tipo":          "ingreso_inicial",
            "monto":          monto_inicial,
            "descripcion":   "Capital inicial al configurar el sistema",
            "saldo_despues":  monto_inicial,
            "fecha":          datetime.now().isoformat()
        }).execute()

        return True, f"✅ Billetera inicializada con Q{monto_inicial:,.2f}"
    except Exception as e:
        return False, f"❌ Error: {e}"

def abonar_billetera(monto: float, nota: str = "") -> tuple[bool, str]:
    if obtener_billetera()["id"] is None:
        return False, "Inicializa la billetera primero en la pestaña Finanzas."
    desc  = nota.strip() or "Abono manual de capital"
    exito = _mover_billetera(monto, "abono_manual", desc)
    nuevo = obtener_billetera()["saldo"]
    return (True,  f"✅ Se agregaron Q{monto:,.2f}. Saldo nuevo: Q{nuevo:,.2f}") if exito \
        else (False, "❌ No se pudo actualizar la billetera.")

def cobrar_ganancia() -> tuple[bool, str]:
    try:
        billetera = obtener_billetera()
        if billetera["id"] is None:
            return False, "La billetera no está configurada."
        
        ganancia_actual = float(billetera.get("ganancia_acumulada", 0.0))
        
        if ganancia_actual <= 0:
            return False, "⚠️ No hay ganancias acumuladas pendientes por cobrar actualmente."

        supabase.table("billetera").update({
            "ganancia_acumulada": 0.00,
            "ultima_actualizacion": datetime.now().isoformat()
        }).eq("id", billetera["id"]).execute()

        return True, f"🎉 Cobro registrado. Has retirado Q{ganancia_actual:,.2f} de ganancias del sistema."
    except Exception as e:
        return False, f"❌ Error al procesar el cobro: {e}"

@st.cache_data(ttl=20)
def obtener_movimientos(limite: int = 30) -> pd.DataFrame:
    resp = (
        supabase.table("movimientos_billetera")
        .select("*").order("fecha", desc=True).limit(limite).execute()
    )
    if not resp.data:
        return pd.DataFrame()
    df = pd.DataFrame(resp.data)
    df["fecha"] = pd.to_datetime(df["fecha"]).dt.strftime("%d/%m/%Y %H:%M")
    return df

# ============================================================
# 5. CONTROL DE REABASTECIMIENTO Y COMPRAS
# ============================================================
def registrar_compra(producto_id: int, cantidad: int, precio_unitario: float, proveedor: str = "", notas: str = "") -> tuple[bool, str]:
    try:
        resp = (
            supabase.table("inventario")
            .select("stock_actual, nombre_producto")
            .eq("id", producto_id).single().execute()
        )
        d            = resp.data
        costo_total  = cantidad * precio_unitario
        billetera    = obtener_billetera()

        if billetera["id"] and billetera["saldo"] < costo_total:
            return False, (
                f"⚠️ Saldo insuficiente. Necesitas Q{costo_total:,.2f} "
                f"pero tienes Q{billetera['saldo']:,.2f}. "
                "Agrega capital en la pestaña Finanzas."
            )

        nuevo_stock = d["stock_actual"] + cantidad

        supabase.table("inventario").update({
            "stock_actual":             nuevo_stock,
            "precio_compra":            precio_unitario,
            "fecha_ultimo_movimiento":  datetime.now().isoformat()
        }).eq("id", producto_id).execute()

        supabase.table("historial_compras").insert({
            "producto_id":      producto_id,
            "cantidad_comprada": cantidad,
            "precio_unitario":  precio_unitario,
            "proveedor":        proveedor or None,
            "notas":            notas or None,
            "fecha_compra":     datetime.now().isoformat(),
            "usuario_id":       st.session_state.get("usuario_id")
        }).execute()

        if billetera["id"]:
            _mover_billetera(
                monto=-costo_total,
                tipo="compra",
                descripcion=f"Compra {cantidad} uds. '{d['nombre_producto']}' a Q{precio_unitario:.2f}/u"
            )

        return True, (
            f"✅ Compra registrada: {cantidad} uds. de '{d['nombre_producto']}'. "
            f"Stock nuevo: {nuevo_stock}. Costo total: Q{costo_total:,.2f}"
        )
    except Exception as e:
        return False, f"❌ Error al registrar compra: {e}"

@st.cache_data(ttl=30)
def obtener_historial_compras(limite: int = 20) -> pd.DataFrame:
    try:
        resp = (
            supabase.table("historial_compras")
            .select("*, inventario(nombre_producto), usuarios(nombre)")
            .order("fecha_compra", desc=True).limit(limite).execute()
        )
        if not resp.data:
            return pd.DataFrame()
        filas = [{
            "Producto":       r["inventario"]["nombre_producto"],
            "Cantidad":       r["cantidad_comprada"],
            "Precio/u":       f"Q{r['precio_unitario']:.2f}",
            "Costo Total":    f"Q{r['costo_total']:.2f}",
            "Proveedor":      r["proveedor"] or "—",
            "Registrado por": r["usuarios"]["nombre"] if r.get("usuarios") else "—",
            "Notas":          r["notas"] or "—",
            "Fecha":          pd.to_datetime(r["fecha_compra"]).strftime("%d/%m/%Y %H:%M")
        } for r in resp.data]
        return pd.DataFrame(filas)
    except Exception:
        return pd.DataFrame()

# ============================================================
# 6. MÓDULO ANALÍTICO (PREDICCIÓN IA)
# ============================================================
def predecir_agotamiento(producto_id: int, stock_actual: int) -> dict:
    df = obtener_historial_ventas(producto_id, dias=30)
    if df.empty or len(df) < 3:
        return {"exito": False, "mensaje": "Se necesitan al menos 3 registros de venta."}

    df["fecha"] = df["fecha_venta"].dt.date
    ventas = (
        df.groupby("fecha")["cantidad_vendida"]
        .sum().reset_index().sort_values("fecha")
    )
    ventas["dia"] = range(len(ventas))
    X = ventas[["dia"]].values
    y = ventas["cantidad_vendida"].values

    modelo = LinearRegression().fit(X, y)
    r2     = modelo.score(X, y)

    venta_hoy    = max(1, modelo.predict([[len(ventas)]])[0])
    dias_cero    = stock_actual / venta_hoy
    dias_futuros = int(dias_cero) + 5

    return {
        "exito":                  True,
        "dias_hasta_agotamiento": round(dias_cero, 1),
        "fecha_agotamiento":      datetime.now().date() + timedelta(days=int(dias_cero)),
        "velocidad_promedio":     round(ventas["cantidad_vendida"].mean(), 2),
        "venta_predicha_diaria":  round(venta_hoy, 2),
        "r2_score":               round(r2, 3),
        "ventas_diarias":         ventas,
        "proyeccion_stock":       [max(0, stock_actual - i * venta_hoy) for i in range(dias_futuros)],
        "fechas_futuras":         [datetime.now().date() + timedelta(days=i) for i in range(dias_futuros)],
        "total_registros":        len(df)
    }

# ============================================================
# 7. INTEGRACIÓN CON ASISTENTE VIRTUAL (GROQ / LLAMA)
# ============================================================
def _construir_contexto() -> str:
    df_inv = obtener_inventario()
    billetera = obtener_billetera()
    fecha_7d = (datetime.now() - timedelta(days=7)).isoformat()
    
    resp_ventas = supabase.table("historial_ventas").select("*, inventario(nombre_producto)").gte("fecha_venta", fecha_7d).execute()
    resumen_ventas = "Ninguna"
    if resp_ventas.data:
        datos_ventas = []
        for r in resp_ventas.data:
            inv_data = r.get("inventario")
            nombre_prod = "Desconocido"
            if isinstance(inv_data, dict):
                nombre_prod = inv_data.get("nombre_producto", "Desconocido")
            elif isinstance(inv_data, list) and len(inv_data) > 0 and isinstance(inv_data[0], dict):
                nombre_prod = inv_data[0].get("nombre_producto", "Desconocido")
            datos_ventas.append({"p": nombre_prod, "c": r.get("cantidad_vendida", 0)})
            
        df_v = pd.DataFrame(datos_ventas)
        if not df_v.empty:
            v_agrup = df_v.groupby("p")["c"].sum().to_dict()
            resumen_ventas = ", ".join([f"{k}({v}u)" for k, v in v_agrup.items()])

    resp_compras = supabase.table("historial_compras").select("*, inventario(nombre_producto)").gte("fecha_compra", fecha_7d).execute()
    resumen_compras = "Ninguna"
    if resp_compras.data:
        datos_compras = []
        for r in resp_compras.data:
            inv_data = r.get("inventario")
            nombre_prod = "Desconocido"
            if isinstance(inv_data, dict):
                nombre_prod = inv_data.get("nombre_producto", "Desconocido")
            elif isinstance(inv_data, list) and len(inv_data) > 0 and isinstance(inv_data[0], dict):
                nombre_prod = inv_data[0].get("nombre_producto", "Desconocido")
            datos_compras.append({"p": nombre_prod, "c": r.get("cantidad_comprada", 0)})
            
        df_c = pd.DataFrame(datos_compras)
        if not df_c.empty:
            c_agrup = df_c.groupby("p")["c"].sum().to_dict()
            resumen_compras = ", ".join([f"{k}({v}u)" for k, v in c_agrup.items()])

    resp_mov = supabase.table("movimientos_billetera").select("tipo, monto, descripcion").order("fecha", desc=True).limit(5).execute()
    resumen_flujo = "Ninguno"
    if resp_mov.data:
        resumen_flujo = " | ".join([f"{m['tipo']}:Q{m['monto']}({m['descripcion'][:15].strip()})" for m in resp_mov.data])

    resumen_usuarios = "Ninguno"
    try:
        resp_users = supabase.table("usuarios").select("nombre, rol").execute()
        if resp_users.data:
            resumen_usuarios = ", ".join([f"{u['nombre']}({u['rol']})" for u in resp_users.data])
    except Exception:
        resumen_usuarios = "No disponible"

    productos_criticos = []
    inventario_sintetizado = []
    
    if not df_inv.empty:
        for _, prod in df_inv.iterrows():
            info_corta = f"[{prod['id']}] {prod['nombre_producto']} ({prod['stock_actual']}/{prod['stock_minimo']}) Q{prod['precio']:.1f}"
            inventario_sintetizado.append(info_corta)
            
            if prod['estado'] != "🟢 OK":
                productos_criticos.append(f"⚠️ {prod['nombre_producto']}({prod['stock_actual']}u)")

    resumen_inv_completo = " | ".join(inventario_sintetizado) if inventario_sintetizado else "Vacío"
    resumen_criticos = ", ".join(productos_criticos) if productos_criticos else "Ninguno. Todo OK."

    lineas = [
        "=== CONTEXTO SISTEMA ===",
        f"Billetera: Q{billetera.get('saldo', 0):,.2f} | Flujos: {resumen_flujo}",
        f"Usuarios: {resumen_usuarios}",
        f"Ventas(7d): {resumen_ventas}",
        f"Compras(7d): {resumen_compras}",
        f"Alertas Stock: {resumen_criticos}",
        "",
        "=== CATÁLOGO INVENTARIO ===",
        resumen_inv_completo
    ]
    return "\n".join(lineas)

def chatear(historial: list, mensaje_usuario: str) -> str:
    api_key = os.getenv("GROQ_API_KEY", "")
    if not api_key:
        return (
            "⚠️ **Falta la API Key de Groq.**\n\n"
            "Verifica que esté agregada en tu archivo `.env` como `GROQ_API_KEY`."
        )
    try:
        cliente  = Groq(api_key=api_key)
        contexto = _construir_contexto()

        system_prompt = f"""Eres un asistente amigable especializado en gestión de inventarios 
para pequeños comercios (abarroterías y librerías) en Guatemala. Tu trabajo es ayudar 
al dueño del negocio a entender su inventario, sus ventas y cuándo necesita reponer productos.

Responde siempre en español, en tono conversacional y sencillo. Si alguien pregunta sobre 
predicciones o estadísticas, explica los resultados de forma simple, sin jerga técnica.
Usa emojis con moderación. Sé directo y útil.

Aquí está el estado actualizado del inventario (al momento de esta consulta):

{contexto}

Con esta información puedes responder sobre:
- Qué producto se vende más o menos
- Cuándo se agotará un producto
- Si conviene hacer un pedido ahora
- Cuánto dinero hay disponible para compras
- Qué productos tienen bajo margen de ganancia
- Recomendaciones generales del negocio

Si no tienes datos suficientes para algo, dilo honestamente."""

        mensajes = [{"role": "system", "content": system_prompt}]
        for msg in historial[-4:]:
            rol = "user" if msg["rol"] == "user" else "assistant"
            mensajes.append({"role": rol, "content": msg["texto"]})
        mensajes.append({"role": "user", "content": mensaje_usuario})

        respuesta = cliente.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=mensajes,
            max_tokens=1024,
            temperature=0.7
        )
        return respuesta.choices[0].message.content

    except Exception as e:
        err = str(e)
        if "invalid_api_key" in err.lower() or "401" in err:
            return "❌ La GROQ_API_KEY es inválida. Verifica el valor en tu .env"
        return f"❌ Error al conectar con Groq: {err}"

# ============================================================
# 8. MÓDULO CRUD DE PRODUCTOS
# ============================================================
def agregar_producto(nombre: str, categoria: str, stock: int, stock_min: int, precio: float, precio_compra: float) -> tuple[bool, str]:
    try:
        existe = supabase.table("inventario").select("id").eq("nombre_producto", nombre.strip()).execute()
        if existe.data:
            return False, f"⚠️ Ya existe un producto con el nombre '{nombre}'."

        supabase.table("inventario").insert({
            "nombre_producto": nombre.strip(),
            "categoria": categoria.strip(),
            "stock_actual": stock,
            "stock_minimo": stock_min,
            "precio": precio,
            "precio_compra": precio_compra,
            "fecha_ultimo_movimiento": datetime.now().isoformat()
        }).execute()

        return True, f"✅ Producto '{nombre}' agregado exitosamente al inventario."
    except Exception as e:
        return False, f"❌ Error al agregar producto: {e}"

def editar_producto(producto_id: int, campos_actualizados: dict) -> tuple[bool, str]:
    try:
        campos_actualizados["fecha_ultimo_movimiento"] = datetime.now().isoformat()
        
        supabase.table("inventario")\
            .update(campos_actualizados)\
            .eq("id", producto_id)\
            .execute()
            
        return True, "✅ Producto actualizado correctamente en la base de datos."
    except Exception as e:
        return False, f"❌ Error al actualizar el producto: {e}"

def eliminar_producto(producto_id: int, nombre_producto: str) -> tuple[bool, str]:
    try:
        supabase.table("inventario").delete().eq("id", producto_id).execute()
        return True, f"🗑️ El producto '{nombre_producto}' ha sido eliminado del sistema."
    except Exception as e:
        return False, f"❌ No se puede eliminar. El producto podría tener ventas asociadas en el historial: {e}"