#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Apr 30 21:24:40 2026

@author: kalebpagel
"""

import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np

st.set_page_config(page_title="DCF Model", layout="wide")

st.title("📊 Advanced DCF Model")

# -------------------------------
# DATA
# -------------------------------
@st.cache_data(ttl=3600)
def load_data(ticker):
    stock = yf.Ticker(ticker)
    return stock.get_info(), stock.history(period="5y")

ticker = st.text_input("Ticker", "AAPL").upper()

info, hist = load_data(ticker)

price = info.get("currentPrice") or 0
beta = info.get("beta") or 1.2
shares = info.get("sharesOutstanding") or 1
revenue = info.get("totalRevenue") or 0
debt = info.get("totalDebt") or 0
cash = info.get("totalCash") or 0

# -------------------------------
# ASSUMPTIONS
# -------------------------------
st.header("Assumptions")

growth = st.slider("Revenue Growth", 0.00, 0.30, 0.05)
margin = st.slider("EBIT Margin", 0.00, 0.50, 0.20)
tax_rate = st.slider("Tax Rate", 0.00, 0.40, 0.25)

dep_pct = st.slider("Depreciation (% of Revenue)", 0.00, 0.20, 0.05)
capex_pct = st.slider("CapEx (% of Revenue)", 0.00, 0.30, 0.08)
wc_pct = st.slider("Change in Working Capital (% of Revenue)", 0.00, 0.20, 0.02)

years = st.slider("Years", 3, 10, 5)
terminal_growth = st.slider("Terminal Growth", 0.00, 0.05, 0.03)

# -------------------------------
# WACC
# -------------------------------
rf = st.slider("Rf", 0.00, 0.08, 0.04)
erp = st.slider("ERP", 0.05, 0.10, 0.06)
rd = st.slider("Cost of Debt", 0.01, 0.12, 0.05)

Re = rf + beta * erp

E = price * shares
D = debt
V = max(E + D, 1)

wacc = (E/V)*Re + (D/V)*rd*(1-tax_rate)

if wacc <= terminal_growth:
    st.error("WACC must be greater than terminal growth")
    st.stop()

# -------------------------------
# DCF MODEL
# -------------------------------
st.header("DCF Calculation")

rev = revenue

revenues = []
fcfs = []
disc_fcfs = []
discount_factors = []

for t in range(1, years+1):

    # Revenue
    rev = rev * (1 + growth)

    # EBIT
    ebit = rev * margin

    # Components
    depreciation = rev * dep_pct
    capex = rev * capex_pct
    wc_change = rev * wc_pct

    # NEW FCF FORMULA
    fcf = ebit*(1-tax_rate) + depreciation - capex - wc_change

    # Discount factor
    discount_factor = 1 / ((1 + wacc)**t)

    # Discounted FCF
    discounted = fcf * discount_factor

    revenues.append(rev)
    fcfs.append(fcf)
    disc_fcfs.append(discounted)
    discount_factors.append(discount_factor)

# Terminal value
terminal_fcf = fcfs[-1]*(1+terminal_growth)
terminal_value = terminal_fcf/(wacc-terminal_growth)
terminal_discounted = terminal_value/((1+wacc)**years)

enterprise_value = sum(disc_fcfs) + terminal_discounted
equity_value = enterprise_value - debt + cash
intrinsic_value = equity_value / shares

# -------------------------------
# OUTPUT
# -------------------------------
st.header("Valuation")

col1, col2, col3 = st.columns(3)
col1.metric("Enterprise Value", f"{enterprise_value:,.0f}")
col2.metric("Equity Value", f"{equity_value:,.0f}")
col3.metric("Intrinsic Value", f"{intrinsic_value:.2f}")

# -------------------------------
# TABLE
# -------------------------------
df = pd.DataFrame({
    "Year": range(1, years+1),
    "Revenue": revenues,
    "FCF": fcfs,
    "Discount Factor": discount_factors,
    "Discounted FCF": disc_fcfs
})

st.dataframe(df, use_container_width=True)