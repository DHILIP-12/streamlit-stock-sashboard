

import streamlit as st
import requests
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime


# PAGE CONFIGURATION 
st.set_page_config(page_title="Real-Time Stock Analytics", layout="wide")

st.title("TESLA Stock Analytics Dashboard")
st.caption("Live stock tracking with trend detection, volatility analysis, and smart signals")

API_KEY = "2b4c923b00484d80ad8a668ae74bccf7"  


# SIDEBAR 
st.sidebar.header("⚙️ Controls")

symbol = st.sidebar.selectbox("Select Stock", ["TSLA"])

interval = st.sidebar.selectbox(
    "Select Timeframe",
    ["1min", "5min", "15min", "30min", "1h", "1day", "1week", "1month"],
    index=6  # Default = 1week
)


# AUTO REFRESH (EVERY 30 MIN)
st.sidebar.info("🔄 Auto-refresh every 30 minutes")
st.markdown(
    """
    <meta http-equiv="refresh" content="1800">
    """,
    unsafe_allow_html=True
)


# DATA FETCH
@st.cache_data(ttl=60)
def fetch_stock(symbol, interval):
    url = f"https://api.twelvedata.com/time_series?symbol={symbol}&interval={interval}&outputsize=200&apikey={API_KEY}"
    return requests.get(url).json()

@st.cache_data(ttl=300)
def fetch_forex():
    url = f"https://api.twelvedata.com/exchange_rate?symbol=USD/INR&apikey={API_KEY}"
    return requests.get(url).json()

# LOAD DATA
data = fetch_stock(symbol, interval)

if "values" not in data:
    st.error("❌ Error fetching stock data")
    st.stop()

df = pd.DataFrame(data["values"]).iloc[::-1]



# CLEAN DATA 
df["datetime"] = pd.to_datetime(df["datetime"])
df["datetime"] = df["datetime"].dt.tz_localize("UTC").dt.tz_convert("Asia/Kolkata")

for col in ["open", "high", "low", "close", "volume"]:
    df[col] = pd.to_numeric(df[col], errors="coerce")

df.set_index("datetime", inplace=True)

if len(df) < 50:
    st.warning("Not enough data for indicators")



# FOREX
forex = fetch_forex()
usd_inr = float(forex.get("rate", 92.66))



# METRICS 
latest = df["close"].iloc[-1]
previous = df["close"].iloc[-2]

change = latest - previous
change_pct = (change / previous) * 100
price_inr = latest * usd_inr



# Volatility
volatility = df["close"].pct_change().std() * 100

col1, col2, col3, col4, col5 = st.columns(5)

col1.metric("💰 USD Price", f"${latest:.2f}")
col2.metric("💱 INR Price", f"₹{price_inr:.2f}")
col3.metric("📈 Change", f"{change:.2f}")
col4.metric("📊 Change %", f"{change_pct:.2f}%")
col5.metric("⚡ Volatility", f"{volatility:.2f}%")




# INDICATORS 
df["MA20"] = df["close"].rolling(20).mean()
df["MA50"] = df["close"].rolling(50).mean()



# SIGNALS 
df["Signal"] = 0
df.loc[df["MA20"] > df["MA50"], "Signal"] = 1
df.loc[df["MA20"] < df["MA50"], "Signal"] = -1

df["Position"] = df["Signal"].diff()

buy = df[df["Position"] == 2]
sell = df[df["Position"] == -2]



# TREND 
if df["MA20"].iloc[-1] > df["MA50"].iloc[-1]:
    trend = "📈 UPTREND"
elif df["MA20"].iloc[-1] < df["MA50"].iloc[-1]:
    trend = "📉 DOWNTREND"
else:
    trend = "⚖️ SIDEWAYS"

st.subheader(f"Market Trend: {trend}")

if interval in ["1week", "1month"]:
    st.info("📊 Long-term trend analysis enabled")



# CHART
fig = go.Figure()

fig.add_trace(go.Candlestick(
    x=df.index,
    open=df["open"],
    high=df["high"],
    low=df["low"],
    close=df["close"],
    name="Price"
))

fig.add_trace(go.Scatter(x=df.index, y=df["MA20"], name="MA20"))
fig.add_trace(go.Scatter(x=df.index, y=df["MA50"], name="MA50"))

fig.add_trace(go.Scatter(
    x=buy.index,
    y=buy["close"],
    mode="markers",
    marker=dict(symbol="triangle-up", size=10),
    name="Buy"
))

fig.add_trace(go.Scatter(
    x=sell.index,
    y=sell["close"],
    mode="markers",
    marker=dict(symbol="triangle-down", size=10),
    name="Sell"
))

fig.update_layout(
    template="plotly_dark",
    title=f"{symbol} Price Chart ({interval})",
    xaxis_title="Time (IST)",
    yaxis_title="Price",
    height=600,
    xaxis_rangeslider_visible=False
)
st.plotly_chart(fig, use_container_width=True)



# VOLUME Analysis
st.subheader("📊 Volume Analysis")
st.bar_chart(df["volume"], height=200)
