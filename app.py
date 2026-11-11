import pandas as pd
import streamlit as st

df = pd.read_csv(r"C:\Users\OLIVIA SHIBU\Documents\PYTHON\STREAMLIT\Python\phones.csv")

st.sidebar.title("Navigation & Filters")

name = st.sidebar.text_input("Enter your name")
if name:
    st.sidebar.success(f"Hello, {name}! Let's explore some smartphones.")

st.sidebar.header("Filter Options")
brand = st.sidebar.selectbox("Select a brand", sorted(df["brand"].unique()))
max_price = st.sidebar.slider("Maximum price (₹)", 0, int(df["price_numeric"].max()), 30000)
only_5g = st.sidebar.checkbox("Show only 5G phones")

st.title("My First Streamlit Application")
st.write("Welcome to the Smartphone Dataset Explorer!")

st.header("Dataset Overview")
c1, c2, c3 = st.columns(3)
c1.metric("Total Phones", len(df))
c2.metric("Average Price", f"₹{df['price_numeric'].mean():,.0f}")
c3.metric("Average Rating", f"{df['rating'][df['rating'] > 0].mean():.2f}")
st.dataframe(df)

st.header("Filter Phones")
result = df[(df["brand"] == brand) & (df["price_numeric"] <= max_price)]
if only_5g:
    result = result[result["5G"] == 1]

st.write(f"{len(result)} phones found")
st.dataframe(result[["model", "price_numeric", "rating", "RAM", "ROM", "capacity"]])

st.header("Search by Model Name")
query = st.text_input("Type a phone name (e.g. iPhone)")
if query:
    found = df[df["model"].str.contains(query, case=False)]
    st.write(f"{len(found)} matches")
    st.dataframe(found[["model", "price_numeric", "rating"]])

st.header("Charts")
st.subheader("Average Price by Brand")
st.bar_chart(df.groupby("brand")["price_numeric"].mean(), color="#FF4B4B")

st.subheader("Average Price by RAM")
st.line_chart(df[df["RAM"].between(1, 24)].groupby("RAM")["price_numeric"].mean(), color="#0000FF")

st.subheader("RAM vs Price")
st.scatter_chart(df[df["RAM"].between(1, 24)], x="RAM", y="price_numeric", color="brand")