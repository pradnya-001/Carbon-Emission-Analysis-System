import streamlit as st
import pandas as pd
from sqlalchemy import create_engine
import matplotlib.pyplot as plt

# ------------------------------
# Connect to MySQL
# ------------------------------
engine = create_engine("mysql+mysqlconnector://carbon_user:YourStrongPassword@localhost/carbon_emissions_db")

# ------------------------------
# Title
# ------------------------------
st.title("🌍 Advanced Carbon Emissions Dashboard")

# ------------------------------
# Fetch Years and Countries
# ------------------------------
years = pd.read_sql("SELECT DISTINCT year FROM emissions ORDER BY year", engine)
countries = pd.read_sql("SELECT DISTINCT entity FROM emissions ORDER BY entity", engine)

# ------------------------------
# Fetch Emissions Table Columns
# ------------------------------
table_info = pd.read_sql("DESCRIBE emissions", engine)
columns = table_info['Field'].tolist()

# ------------------------------
# Sidebar Filters
# ------------------------------
st.sidebar.header("Filters")

# Year Selection
year_selected = st.sidebar.slider(
    "Select Year",
    int(years.year.min()),
    int(years.year.max()),
    int(years.year.max())
)

# Compare with another year
compare_year = st.sidebar.checkbox("Compare with another year?")
if compare_year:
    year_selected_2 = st.sidebar.slider(
        "Select second Year",
        int(years.year.min()),
        int(years.year.max()),
        int(years.year.max()) - 1
    )

# Country Filter
country_selected = st.sidebar.multiselect(
    "Select Countries (optional)",
    options=countries['entity']
)

# Attribute Selection
attributes_selected = st.sidebar.multiselect(
    "Select Attributes to Fetch",
    options=columns,
    default=['entity', 'year', 'value_co2_emissions_kt_by_country']
)

# ------------------------------
# Prepare Query
# ------------------------------
query = f"SELECT {', '.join(attributes_selected)} FROM emissions WHERE year = {year_selected}"
if country_selected:
    country_str = ",".join([f"'{c}'" for c in country_selected])
    query += f" AND entity IN ({country_str})"

# ------------------------------
# Load Data
# ------------------------------
try:
    data = pd.read_sql(query, engine)
    data.columns = data.columns.str.strip().str.lower()  # Normalize column names
except Exception as e:
    st.error(f"Error fetching data: {e}")
    data = pd.DataFrame()

# ------------------------------
# Compare with second year
# ------------------------------
if compare_year and not data.empty:
    query2 = f"SELECT {', '.join(attributes_selected)} FROM emissions WHERE year = {year_selected_2}"
    if country_selected:
        query2 += f" AND entity IN ({country_str})"
    data2 = pd.read_sql(query2, engine)
    data2.columns = data2.columns.str.strip().str.lower()

    merge_key = 'entity' if 'entity' in data.columns else data.columns[0]

    merged_data = pd.merge(
        data, data2,
        on=merge_key,
        how='outer',
        suffixes=(f'_{year_selected}', f'_{year_selected_2}')
    )

    # Remove duplicate columns
    merged_data = merged_data.loc[:, ~merged_data.columns.duplicated()]

    st.subheader(f"Comparison: {year_selected} vs {year_selected_2}")
    st.dataframe(merged_data)

# ------------------------------
# Display Data
# ------------------------------
st.subheader(f"Emissions Data for {year_selected}")
st.dataframe(data)

# ------------------------------
# Visualizations
# ------------------------------
numeric_columns = data.select_dtypes(include=['int64', 'float64']).columns.tolist()
if numeric_columns:
    st.subheader("Bar Charts for Selected Numeric Attributes")

    if 'entity' in data.columns:
        for col in numeric_columns:
            st.bar_chart(data.set_index('entity')[col])
    else:
        st.warning("No 'entity' column found for bar chart indexing.")

    # Scatter Plot Option
    if len(numeric_columns) >= 2:
        x_attr = st.selectbox("Select X-axis for scatter plot", numeric_columns, index=0)
        y_attr = st.selectbox("Select Y-axis for scatter plot", numeric_columns, index=1)
        fig, ax = plt.subplots()
        ax.scatter(data[x_attr], data[y_attr])
        ax.set_xlabel(x_attr)
        ax.set_ylabel(y_attr)
        ax.set_title(f"{y_attr} vs {x_attr}")
        st.pyplot(fig)

# ------------------------------
# Download Data
# ------------------------------
if not data.empty:
    st.download_button(
        label="Download Filtered Data",
        data=data.to_csv(index=False),
        file_name=f"emissions_filtered_{year_selected}.csv",
        mime='text/csv'
    )
