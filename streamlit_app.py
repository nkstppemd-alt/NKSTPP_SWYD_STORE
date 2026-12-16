
import streamlit as st
import pandas as pd
import requests

st.set_page_config(
    page_title="NKSTPP Switchyard Store",
    page_icon="⚡",
    layout="wide"
)

API_URL = "https://script.google.com/macros/s/AKfycbw8xZTvEmAz51gcYaNLBHqrKyglf6yu-Giswzm99_FNQ-Q7r257wrIWYGfgZ4WNR3obdA/exec"


@st.cache_data(ttl=30)
def load_inventory():

    response = requests.get(API_URL, timeout=30)
    response.raise_for_status()

    result = response.json()

    if result.get("status") != "success":
        raise Exception(result.get("message", "API error"))

    return pd.DataFrame(result["data"])


# SIDEBAR
st.sidebar.title("⚡ NKSTPP SWITCHYARD STORE")

menu = st.sidebar.radio(
    "Navigation",
    [
        "Material Inventory",
        "Dashboard",
        "Material Withdrawal",
        "Withdrawal History"
    ]
)


# LOAD INVENTORY
try:
    df = load_inventory()
except Exception as e:
    st.error(f"Inventory API Error: {e}")
    st.stop()


# DASHBOARD
if menu == "Dashboard":

    st.title("NKSTPP Switchyard Store Management")

    st.success("Google Sheets API Connected")

    col1, col2 = st.columns(2)

    col1.metric("Total Materials", len(df))

    total_qty = pd.to_numeric(
        df["Quantity"], errors="coerce"
    ).sum()

    col2.metric("Total Stock Quantity", int(total_qty))

    st.subheader("Material Overview")

    st.dataframe(
        df.head(10),
        use_container_width=True,
        hide_index=True
    )


# MATERIAL INVENTORY
elif menu == "Material Inventory":

    st.title("Material Inventory")

    st.caption("Live inventory from Google Sheets")

    st.metric("Total Materials", len(df))

    search = st.text_input(
        "Search by Material Name, Serial Code or Location"
    )

    if search:

        mask = df.astype(str).apply(
            lambda col: col.str.contains(
                search,
                case=False,
                na=False,
                regex=False
            )
        ).any(axis=1)

        filtered_df = df[mask]

    else:
        filtered_df = df

    st.metric("Matching Records", len(filtered_df))

    st.dataframe(
        filtered_df,
        use_container_width=True,
        hide_index=True
    )

    if st.button("Refresh Inventory"):
        load_inventory.clear()
        st.rerun()


# MATERIAL WITHDRAWAL
elif menu == "Material Withdrawal":

    st.title("Material Withdrawal")

    st.info(
        "Withdrawal module will be developed next."
    )


# WITHDRAWAL HISTORY
elif menu == "Withdrawal History":

    st.title("Withdrawal History")

    st.info(
        "Withdrawal history module will be developed next."
    )

