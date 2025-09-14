import yfinance as yf
import pandas as pd
import numpy as np
from nltk.sentiment.vader import SentimentIntensityAnalyzer
import requests
from bs4 import BeautifulSoup


def fetch_sentiment():
    url = "https://www.moneycontrol.com/news/business/stocks/"
    page = requests.get(url)
    soup = BeautifulSoup(page.content, "html.parser")
    headlines = [h.text for h in soup.find_all("h2")[:10]]
    sia = SentimentIntensityAnalyzer()
    scores = [sia.polarity_scores(h)['compound'] for h in headlines]
    return np.mean(scores) if scores else 0


def fetch_stock_data(ticker):
    try:
        stock = yf.Ticker(ticker)
        df = stock.history(start="2019-01-01", end=pd.Timestamp.today(), interval="1d", auto_adjust=True)

        if df.empty or 'Close' not in df.columns:
            raise ValueError(f"No valid 'Close' data for {ticker}")

        df['MA20'] = df['Close'].rolling(window=20).mean()
        df['RSI'] = 100 - (100 / (1 + df['Close'].pct_change().rolling(14).mean()))
        df.dropna(inplace=True)
        df.reset_index(inplace=True)
        df['Date'] = pd.to_datetime(df['Date']).dt.date
        return df

    except Exception as e:
        raise RuntimeError(f"Failed to fetch or process {ticker}: {e}")


def generate_signal(df, sentiment):
    # Ensure latest row is a dictionary of float values
    latest = df.iloc[-1].to_dict()

    rsi = float(latest.get('RSI', 50))  # Default to neutral if missing
    ma20 = float(latest.get('MA20', latest['Close']))
    close = float(latest['Close'])

    # Rule-based logic
    if rsi < 30 and sentiment > 0.2 and close < ma20:
        return "BUY"
    elif rsi > 70 and sentiment < -0.2 and close > ma20:
        return "SELL"
    else:
        return "HOLD"
