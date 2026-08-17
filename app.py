import streamlit as st
import pandas as pd
import numpy as np

st.set_page_config(page_title="USA Shoppers AI", page_icon="🇺🇸", layout="wide")
st.title("🇺🇸 USA Shoppers AI")
st.caption("Detector de oportunidades: tendencia + precio + margen + competencia + potencial de contenido.")

st.sidebar.header("Configuración")
shipping = st.sidebar.number_input("Envío por unidad (USD)", 0.0, 100.0, 8.0, 0.5)
other_costs = st.sidebar.number_input("Otros costos por unidad (USD)", 0.0, 100.0, 2.0, 0.5)
fx = st.sidebar.number_input("USD → COP", 1000.0, 10000.0, 4000.0, 50.0)
target_margin = st.sidebar.slider("Margen objetivo", 0.0, 0.80, 0.30, 0.01)

template = pd.DataFrame({
    "producto":["Nike Pegasus","Adidas Adizero","Mochila infantil"],
    "categoria":["Shoes","Shoes","Kids"],
    "precio_usa_usd":[49.99,59.99,24.99],
    "precio_colombia_cop":[399000,449000,189000],
    "trend_7d":[28,18,35],
    "trend_30d":[52,44,60],
    "competencia":[35,50,25],
    "engagement":[72,65,81],
    "stock_score":[80,70,90],
})

st.download_button("⬇️ Descargar plantilla CSV",
    template.to_csv(index=False).encode("utf-8"),
    "usa_shoppers_productos.csv","text/csv")

uploaded = st.file_uploader("Sube tu CSV de productos", type=["csv"])
df = pd.read_csv(uploaded) if uploaded else template.copy()

required = ["producto","precio_usa_usd","precio_colombia_cop","trend_7d","trend_30d","competencia","engagement","stock_score"]
missing = [c for c in required if c not in df.columns]
if missing:
    st.error("Faltan columnas: " + ", ".join(missing))
    st.stop()

for c in required[1:]:
    df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0)

df["costo_puesto_usd"] = df["precio_usa_usd"] + shipping + other_costs
df["costo_puesto_cop"] = df["costo_puesto_usd"] * fx
df["utilidad_estimada_cop"] = df["precio_colombia_cop"] - df["costo_puesto_cop"]
df["margen_estimado"] = np.where(df["precio_colombia_cop"] > 0,
                                 df["utilidad_estimada_cop"]/df["precio_colombia_cop"], 0)

trend = df["trend_7d"].clip(0,100)*0.45 + df["trend_30d"].clip(0,100)*0.55
margin_score = (((df["margen_estimado"].clip(-0.2,0.7)+0.2)/0.9)*100).clip(0,100)
df["score"] = (trend*0.30 + margin_score*0.30 +
               (100-df["competencia"].clip(0,100))*0.15 +
               df["engagement"].clip(0,100)*0.15 +
               df["stock_score"].clip(0,100)*0.10).round(1)

def decision(r):
    if r.score >= 80 and r.margen_estimado >= target_margin: return "🟢 COMPRAR / PROBAR"
    if r.score >= 65: return "🟡 VIGILAR / TEST LIVE"
    return "🔴 DESCARTAR"

df["decision"] = df.apply(decision, axis=1)

def reason(r):
    x=[]
    if r.trend_7d >= 25 or r.trend_30d >= 50: x.append("tendencia creciente")
    if r.margen_estimado >= target_margin: x.append("margen atractivo")
    if r.competencia <= 35: x.append("competencia relativamente baja")
    if r.engagement >= 70: x.append("buen potencial de contenido")
    return ", ".join(x) or "señales insuficientes"

df["por_que"] = df.apply(reason, axis=1)
ranked = df.sort_values("score", ascending=False)

st.subheader("🏆 Ranking de oportunidades")
show = ranked[["producto","categoria","precio_usa_usd","precio_colombia_cop","costo_puesto_cop",
               "utilidad_estimada_cop","margen_estimado","score","decision","por_que"]].copy()
show["margen_estimado"] = (show["margen_estimado"]*100).round(1).astype(str)+"%"
st.dataframe(show, use_container_width=True, hide_index=True)

best = ranked.iloc[0]
a,b,c,d = st.columns(4)
a.metric("Mejor oportunidad", str(best["producto"]))
b.metric("Score", f'{best["score"]}/100')
c.metric("Margen", f'{best["margen_estimado"]*100:.1f}%')
d.metric("Utilidad estimada", f'{best["utilidad_estimada_cop"]:,.0f} COP')

st.subheader("🎥 Productos para probar en Live")
for _, r in ranked[ranked["score"] >= 65].head(10).iterrows():
    st.markdown(f"**{r.producto}** — {r.decision} · Score **{r.score}/100**")
    st.caption(f'Hook: “Encontramos esta oportunidad en USA por ${r.precio_usa_usd:.2f}…”')

st.subheader("🧠 Próxima capa")
st.write("Conectar APIs/feed permitidos de tendencias, marketplaces, proveedores y datos de Colombia; luego usar IA para investigar cada candidato, explicar el score y generar guiones de Reels/Lives.")
