import streamlit as st
import pandas as pd
import plotly.express as px


@st.cache_data
def get_data():
    df = pd.read_csv("../data/government_expenditures.csv")
    # Ensure TIME is sorted correctly for charts
    df = df.sort_values(by="Time")
    return df

df = get_data()

# --- HIERARCHY MAPPING (Derived from Image) ---
# This maps the flat 'Item' names to their respective levels
hierarchy = {
    "Receipts": {
        "Fiscal and parafiscal receipts": {
            "Direct taxes": ["Households", "Corporations", "Other sectors"],
            "Indirect taxes": [],
            "Actual social contributions": [],
            "Taxes on capital": []
        },
        "Non-fiscal and non-parafiscal receipts": {
            "Imputed social contributions": [],
            "Received interests": [],
            "Other property income": [],
            "Current transfers from other sectors and received subsidies": [],
            "Current sales of produced goods and services": [],
            "Capital transfers from other sectors": []
        }
    },
    "Expenditure": {
        "Current expenses excluding interest charges": {
            "Compensation of employees": [],
            "Social benefits": ["In cash", "In kind provided by market producers"],
            "Subsidies": [],
            "Intermediate consumption and paid taxes": [],
            "Current transfers to households": [],
            "Current transfers to companies": [],
            "Current transfers to the rest of the world (ROW)": []
        },
        "Interest charges": {
            "Interest charges": []
        },
        "Capital expenditure": {
            "Gross fixed capital formation": [],
            "Capital transfers to other sectors": []
        }
    }
}

# --- DRILL-DOWN FILTERS ---
st.sidebar.header("Level Selection")

# Level 1 Filter
l1_choice = st.sidebar.selectbox("Level 1 (Main)", list(hierarchy.keys()))

# Level 2 Filter
l2_options = list(hierarchy[l1_choice].keys())
l2_choice = st.sidebar.selectbox("Level 2 (Group)", l2_options)

# Level 3 Filter
l3_options = list(hierarchy[l1_choice][l2_choice].keys())
l3_choice = st.sidebar.selectbox("Level 3 (Category)", l3_options)

# Level 4 Filter (Conditional)
l4_options = hierarchy[l1_choice][l2_choice][l3_choice]
if l4_options:
    l4_choice = st.sidebar.selectbox("Level 4 (Detail)", l4_options)
    final_item = l4_choice
else:
    final_item = l3_choice

# Dashboard Title
st.set_page_config(page_title="Economic Data Explorer", layout="wide")
st.title("📊 Economic Indicators Dashboard")
st.markdown("Exploring quarterly data trends and distributions.")

# --- SIDEBAR FILTERS ---
st.sidebar.header("Filters")
unit_options = df['Unit'].unique().tolist()
selected_unit = st.sidebar.selectbox("Select Unit", unit_options)

adj_options = df[df['Unit'] == selected_unit]['Adjustment'].unique().tolist()
selected_adj = st.sidebar.selectbox("Select Adjustment Type", adj_options)

# Filter dataframe based on selections
filtered_df = df[(df['Unit'] == selected_unit) & (df['Adjustment'] == selected_adj)]

# Filter the original CSV data based on the drill-down selection
filtered_df_levels = filtered_df[filtered_df['Item'] == final_item]

if not filtered_df_levels.empty:
    st.subheader(f"Data for: {final_item}")
    
    # Visualization: Trend of selected item
    fig = px.line(filtered_df_levels, x="Time", y="Value", markers=True,
                  title=f"Trend for {final_item}")
    st.plotly_chart(fig, use_container_width=True)
    
    # Show context: Comparison with others in the same level
    st.subheader("Contextual Comparison")
    all_peers = filtered_df[filtered_df['Item'].isin(l3_options)].copy()

    if all_peers.empty:
        st.info("No peers available for contextual comparison.")
    else:
        # Let user pick display mode: Absolute values or stacked percentages
        display_mode = st.radio("Display mode", ("Absolute", "Percentage"))

        if display_mode == "Percentage":
            # Compute fraction per Time so stacked bars sum to 1 (100%)
            sum_per_time = all_peers.groupby("Time")["Value"].transform("sum")
            # Avoid division by zero
            sum_per_time_replaced = sum_per_time.replace(0, pd.NA)
            all_peers["Frac"] = (all_peers["Value"] / sum_per_time_replaced).fillna(0)

            fig_comp = px.bar(
                all_peers,
                x="Time",
                y="Frac",
                color="Item",
                barmode="stack",
                title=f"Comparison within {l2_choice} (Stacked percentages)",
                labels={"Frac": "Share"}
            )
            fig_comp.update_yaxes(tickformat=".0%", title="Share")
        else:
            fig_comp = px.bar(
                all_peers,
                x="Time",
                y="Value",
                color="Item",
                barmode="stack",
                title=f"Comparison within {l2_choice} (Absolute)",
                labels={"Value": selected_unit}
            )

        st.plotly_chart(fig_comp, use_container_width=True)
else:
    st.warning(f"No data available in the snippet for '{final_item}'")

# # --- MAIN CONTENT ---
# col1, col2 = st.columns([2, 1])

# with col1:
#     st.subheader(f"Timeline: {selected_unit}")
#     # Line chart for items over time
#     fig_line = px.line(
#         filtered_df, 
#         x="Time", 
#         y="Value", 
#         color="Item",
#         markers=True,
#         title=f"Trend Over Time ({selected_adj})",
#         labels={"Value": selected_unit}
#     )
#     st.plotly_chart(fig_line, use_container_width=True)

# with col2:
#     # Pie chart makes the most sense for 'Millions of euro' units 
#     # as they represent absolute parts of a whole (unlike percentages)
#     if "Millions of euro" in selected_unit:
#         st.subheader("Distribution")
#         # Let user pick a specific quarter for the pie chart
#         available_quarters = sorted(filtered_df['Time'].unique())
#         selected_q = st.selectbox("Select Quarter for Pie Chart", available_quarters, index=len(available_quarters)-1)
        
#         pie_data = filtered_df[filtered_df['Time'] == selected_q]
        
#         fig_pie = px.pie(
#             pie_data, 
#             values='Value', 
#             names='Item', 
#             title=f"Item Breakdown ({selected_q})",
#             hole=0.4
#         )
#         st.plotly_chart(fig_pie, use_container_width=True)
#     else:
#         st.info("Pie charts are disabled for Percentage units as they do not represent parts of a single whole.")

# --- DATA TABLE ---
with st.expander("📁 View Raw Data Snippet"):
    st.dataframe(filtered_df, use_container_width=True)
    
st.caption("Data source: CSV provided by the nbb.")