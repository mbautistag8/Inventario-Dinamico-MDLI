import streamlit as st
import streamlit.components.v1 as components
import os

def renderizar(chatear):
    st.header("💬 Asistente de Inventario con IA")
    st.markdown("Pregúntame cualquier cosa sobre tu negocio en lenguaje natural. No necesitas saber de estadística.")

    # Aviso si falta la API Key de Groq
    if not os.getenv("GROQ_API_KEY"):
        st.warning("""
**⚠️ Para activar el chatbot necesitas una API Key de Groq (gratis, sin tarjeta).**

**Pasos para obtenerla en 2 minutos:**
1. Ve a [console.groq.com](https://console.groq.com)
2. Inicia sesión con tu cuenta de Google
3. En el menú lateral: **API Keys → Create API Key**
4. Copia la clave y agrégala a tu `.env`:
5. Reinicia la app: `streamlit run app.py`
        """)

# Inicializar historial del chat en la sesión
    if "chat_historial" not in st.session_state:
        st.session_state["chat_historial"] = []

    # Botones de preguntas rápidas
    st.markdown("#### 💡 Preguntas rápidas:")
    pregunta_rapida = None

    bq1, bq2, bq3 = st.columns(3)
    with bq1:
        if st.button("🏆 ¿Cuál se vende más?"):
            pregunta_rapida = "¿Cuál es mi producto más vendido?"
        if st.button("💸 ¿Tengo para reponer?"):
            pregunta_rapida = "¿Tengo suficiente dinero en la billetera para reponer los productos que están con stock bajo?"
    with bq2:
        if st.button("⏳ ¿Qué se agota pronto?"):
            pregunta_rapida = "¿Qué productos se me van a agotar más pronto?"
        if st.button("📈 ¿Qué deja más ganancia?"):
            pregunta_rapida = "¿Cuál de mis productos me deja mayor margen de ganancia?"
    with bq3:
        if st.button("🛒 ¿Qué debo pedir esta semana?"):
            pregunta_rapida = "¿Qué productos me recomiendas pedir esta semana y por qué?"
        if st.button("📋 Resumen general del negocio"):
            pregunta_rapida = "Dame un resumen general de cómo está mi negocio hoy."

    st.divider()

    # ── Construir HTML del historial ──
    if st.session_state["chat_historial"]:
        burbujas_html = ""
        for msg in st.session_state["chat_historial"]:
            css   = "chat-user" if msg["rol"] == "user" else "chat-bot"
            icono = "👤" if msg["rol"] == "user" else "🤖"
            texto = msg["texto"].replace("\n", "<br>").replace("<", "&lt;").replace(">", "&gt;").replace("&lt;br&gt;", "<br>")
            burbujas_html += f'<div class="{css}">{icono} {texto}</div>\n'
    else:
        burbujas_html = '<div class="chat-empty">💬 Aún no hay mensajes.<br>Escribe una pregunta o usa los botones de arriba.</div>'

    # Renderizar contenedor con scroll usando components.html
    components.html(f"""
    <style>
        body {{ margin:0; padding:0; background:transparent; }}
        .chat-wrapper {{
            height: 400px;
            overflow-y: auto;
            padding: 14px;
            background: #0d0d1a;
            border: 1px solid #0f3460;
            border-radius: 12px;
            display: flex;
            flex-direction: column;
            gap: 8px;
            scroll-behavior: smooth;
        }}
        .chat-wrapper::-webkit-scrollbar {{ width: 5px; }}
        .chat-wrapper::-webkit-scrollbar-track {{ background: #1a1a2e; border-radius: 10px; }}
        .chat-wrapper::-webkit-scrollbar-thumb {{ background: #e94560; border-radius: 10px; }}
        .chat-user {{
            background:#0f3460; color:white; padding:10px 16px;
            border-radius:18px 18px 4px 18px; margin:4px 0 4px 20%;
            word-wrap:break-word; font-family:'IBM Plex Sans',sans-serif; font-size:0.9rem;
        }}
        .chat-bot {{
            background:#1a1a2e; color:#e0e0e0; padding:10px 16px;
            border-radius:18px 18px 18px 4px; margin:4px 20% 4px 0;
            border:1px solid #0f3460; word-wrap:break-word;
            font-family:'IBM Plex Sans',sans-serif; font-size:0.9rem;
        }}
        .chat-empty {{
            color:#a8b2d8; text-align:center;
            margin:auto; font-size:0.9rem; opacity:0.6;
            font-family:'IBM Plex Sans',sans-serif;
        }}
    </style>
    <div class="chat-wrapper" id="chat-box">
        {burbujas_html}
    </div>
    <script>
        const box = document.getElementById("chat-box");
        if (box) box.scrollTop = box.scrollHeight;
    </script>
    """, height=430)

    # ── Input con soporte para Enter ──
    with st.form("form_chat", clear_on_submit=True):
        fi1, fi2 = st.columns([5, 1])
        with fi1:
            texto_u = st.text_input(
                "Mensaje:", value=pregunta_rapida or "",
                placeholder="Escribe aquí y presiona Enter o el botón →",
                key="input_chat", label_visibility="collapsed"
            )
        with fi2:
            enviar = st.form_submit_button("Enviar →", use_container_width=True)

    # Procesar mensaje (del form o de un botón rápido)
    mensaje_final = pregunta_rapida or (texto_u.strip() if enviar and texto_u.strip() else None)

    if mensaje_final:
        st.session_state["chat_historial"].append({"rol": "user", "texto": mensaje_final})

        with st.spinner("El asistente está analizando tu inventario..."):
            respuesta = chatear(
                historial=st.session_state["chat_historial"][:-1],
                mensaje_usuario=mensaje_final
            )

        st.session_state["chat_historial"].append({"rol": "assistant", "texto": respuesta})
        st.rerun()

    # Limpiar conversación
    if st.session_state["chat_historial"]:
        if st.button("🗑️ Limpiar conversación"):
            st.session_state["chat_historial"] = []
            st.rerun()