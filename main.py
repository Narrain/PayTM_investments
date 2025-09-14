import streamlit as st
from signal_logic import fetch_sentiment, fetch_stock_data, generate_signal
import matplotlib.pyplot as plt
import pandas as pd
import datetime
import pytz
import nltk

nltk.download('vader_lexicon')

# ─────────────────────────────────────────────
# 📊 Dashboard Setup
st.set_page_config(page_title="Stock Signal Engine", layout="wide")
st.title("📈 Modular Stock Signal Dashboard")

# 📘 Tactical Signal Guide
st.markdown("### 🧭 Tactical Signal Interpretation")
st.markdown("""
| Signal | Meaning | Action |
|--------|---------|--------|
| **BUY** | Conditions favor tactical entry | Allocate capital (within budget) |
| **SELL** | Conditions favor exit or trimming | Reduce or exit position |
| **HOLD** | No tactical trigger met | Maintain current position, no new action |
""")

# ─────────────────────────────────────────────
# 🔀 Tabs
tab1, tab2, tab3 = st.tabs(["📌 Tactical Signals", "📅 Historical Review", "💼 Portfolio Tracker"])

# 🔍 Stock Universe
stock_list = ["INFY.NS", "RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "ICICIBANK.NS"]

# ─────────────────────────────────────────────
# 📌 TAB 1: Tactical Signals Table
with tab1:
    st.header("📌 Tactical Signals Overview")

    # ⏰ Market Status
    india_tz = pytz.timezone("Asia/Kolkata")
    now = datetime.datetime.now(india_tz)
    weekday = now.weekday()
    hour = now.hour
    minute = now.minute

    if weekday >= 5:
        market_status = "Weekend — Pre-Market Advice for Monday"
    elif hour < 9 or (hour == 9 and minute < 15):
        market_status = "Pre-Market"
    elif hour >= 15 and minute >= 30:
        market_status = "Post-Market Review"
    else:
        market_status = "Live Market Hours"

    st.info(f"🕒 Market Status: **{market_status}**")

    # 💰 Budget Inputs
    st.sidebar.subheader("💰 Investment Budget")
    daily_budget = st.sidebar.number_input("Daily Budget (₹)", value=5000)
    sentiment = fetch_sentiment()
    st.sidebar.metric("📊 Market Sentiment", f"{sentiment:.2f}")

    # 📋 Tactical Table
    signal_rows = []
    for ticker in stock_list:
        try:
            df = fetch_stock_data(ticker)
            signal = generate_signal(df, sentiment)
            latest = df.iloc[-1]
            allocation = 0 if signal != "BUY" else min(daily_budget, latest['Close'] * 10)
            budget_fit = "✅" if allocation <= daily_budget else "❌"

            signal_rows.append({
                "Stock": ticker,
                "Signal": signal,
                "RSI": round(latest['RSI'], 2),
                "MA20": f"₹{latest['MA20']:.2f}",
                "Price": f"₹{latest['Close']:.2f}",
                "Sentiment": f"{sentiment:.2f}",
                "Suggested ₹": f"₹{allocation:.2f}" if signal == "BUY" else "—",
                "Budget Fit": budget_fit
            })

        except Exception as e:
            signal_rows.append({
                "Stock": ticker,
                "Signal": "⚠️ Error",
                "RSI": "—",
                "MA20": "—",
                "Price": "—",
                "Sentiment": "—",
                "Suggested ₹": "—",
                "Budget Fit": "—"
            })

    signal_df = pd.DataFrame(signal_rows)
    st.dataframe(signal_df, width='stretch')

    selected_stock = st.selectbox("🔍 Select a stock for detailed view", ["—"] + list(signal_df["Stock"]))

    if selected_stock != "—":
        st.subheader(f"📊 Tactical Breakdown: {selected_stock}")
        try:
            df = fetch_stock_data(selected_stock)
            signal = generate_signal(df, sentiment)
            latest = df.iloc[-1]
            allocation = 0 if signal != "BUY" else min(daily_budget, latest['Close'] * 10)

            st.write(f"**Signal:** `{signal}`")
            st.write(f"**RSI:** {latest['RSI']:.2f}")
            st.write(f"**MA20:** ₹{latest['MA20']:.2f}")
            st.write(f"**Close Price:** ₹{latest['Close']:.2f}")
            if signal == "BUY":
                st.write(f"**Suggested Allocation:** ₹{allocation:.2f}")

            fig, ax = plt.subplots()
            ax.plot(df['Date'], df['Close'], label='Close Price', color='blue')
            ax.plot(df['Date'], df['MA20'], label='MA20', color='orange')
            ax.set_title(f"{selected_stock} Price vs MA20")
            ax.legend()
            st.pyplot(fig)

        except Exception as e:
            st.error(f"⚠️ Error loading data for {selected_stock}: {e}")

# ─────────────────────────────────────────────
# 📅 TAB 2: Historical Review
with tab2:
    st.header("📅 Review Past Predictions")
    selected_stock = st.selectbox("Choose a stock for history", stock_list, key="history_stock")
    selected_date = st.date_input("Pick a historical date", value=datetime.date(2023, 9, 1))

    try:
        df = fetch_stock_data(selected_stock)
        if selected_date not in df['Date'].values:
            st.warning("Selected date not available in data.")
        else:
            idx = df[df['Date'] == selected_date].index[0]
            if idx >= len(df) - 1:
                st.warning("No next-day data available for comparison.")
            else:
                df_slice = df.iloc[:idx + 1].copy()
                signal = generate_signal(df_slice, sentiment)

                today_close = df.iloc[idx]['Close']
                tomorrow_close = df.iloc[idx + 1]['Close']
                movement = "UP" if tomorrow_close > today_close else "DOWN"
                match = "✅ Match" if (signal == "BUY" and movement == "UP") or \
                                       (signal == "SELL" and movement == "DOWN") else "❌ Miss"

                st.subheader(f"📍 Prediction on {selected_date}")
                st.write(f"**Signal:** `{signal}`")
                st.write(f"**Actual Movement:** `{movement}`")
                st.write(f"**Advice Accuracy:** {match}")
                st.write(f"**Close on {selected_date}:** ₹{today_close:.2f}")
                st.write(f"**Close on next day:** ₹{tomorrow_close:.2f}")

                fig, ax = plt.subplots()
                ax.plot(df['Date'], df['Close'], label='Close Price', color='blue')
                ax.axvline(selected_date, color='red', linestyle='--', label='Selected Date')
                ax.set_title(f"{selected_stock} Price History")
                ax.legend()
                st.pyplot(fig)

    except Exception as e:
        st.error(f"⚠️ Error loading historical data: {e}")

# ─────────────────────────────────────────────
# 💼 TAB 3: Portfolio Tracker (Placeholder)
with tab3:
    st.header("💼 Portfolio Tracker (Coming Soon)")
    st.info("This module will let you log trades, simulate performance, and track advice accuracy.")
    st.write("- Log BUY/SELL actions")
    st.write("- Track unrealized gains/losses")
    st.write("- Evaluate model accuracy over time")
    st.write("- Get correction suggestions based on hindsight")
