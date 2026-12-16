
import streamlit as st
import pandas as pd
import requests

st.set_page_config(
    page_title="NKSTPP Switchyard Store",
    page_icon="⚡",
    layout="wide"
)

API_URL = "https://script.google.com/macros/s/AKfycbw8xZTvEmAz51gcYaNLBHqrKyglf6yu-Giswzm99_FNQ-Q7r257wrIWYGfgZ4WNR3obdA/exec"


# LOAD INVENTORY
@st.cache_data(ttl=30)
def load_inventory():

    response = requests.get(API_URL, timeout=30)
    response.raise_for_status()

    result = response.json()

    if result.get("status") != "success":
        raise Exception(result.get("message", "API error"))

    return pd.DataFrame(result["data"])


# LOAD WITHDRAWAL HISTORY
def load_history():

    response = requests.get(
        API_URL,
        params={"action": "history"},
        timeout=30
    )

    response.raise_for_status()

    result = response.json()

    if result.get("status") != "success":
        raise Exception(result.get("message", "History API error"))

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


# SUCCESS MESSAGE
if "withdrawal_success" in st.session_state:
    st.success(st.session_state.pop("withdrawal_success"))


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

    st.caption("Select material and enter withdrawal details.")

    required_columns = [
        "Material/Serial Code",
        "Material Name",
        "Quantity"
    ]

    if not all(col in df.columns for col in required_columns):

        st.error("Required inventory columns are missing.")

    else:

        materials = df[
            df["Material/Serial Code"].astype(str).str.strip() != ""
        ].copy()

        materials["Material/Serial Code"] = (
            materials["Material/Serial Code"].astype(str).str.strip()
        )

        materials = materials.drop_duplicates(
            subset=["Material/Serial Code"]
        )

        material_codes = materials[
            "Material/Serial Code"
        ].tolist()

        if not material_codes:

            st.warning("No materials available.")

        else:

            selected_code = st.selectbox(
                "Select Material",
                material_codes,
                format_func=lambda code: (
                    f"{code} | "
                    f"{materials.loc[materials['Material/Serial Code'] == code, 'Material Name'].iloc[0]}"
                )
            )

            selected_material = materials[
                materials["Material/Serial Code"] == selected_code
            ].iloc[0]

            available_stock = pd.to_numeric(
                selected_material["Quantity"],
                errors="coerce"
            )

            st.divider()

            col1, col2 = st.columns(2)

            col1.text_input(
                "Material / Serial Code",
                value=selected_code,
                disabled=True
            )

            col2.text_input(
                "Material Name",
                value=str(selected_material["Material Name"]),
                disabled=True
            )

            if pd.isna(available_stock) or available_stock < 0:

                st.error("Invalid available stock.")

            elif available_stock == 0:

                st.warning("This material is currently out of stock.")

            else:

                st.metric("Available Stock", available_stock)

                with st.form("withdrawal_form"):

                    withdraw_qty = st.number_input(
                        "Withdrawal Quantity",
                        min_value=0.01,
                        max_value=float(available_stock),
                        value=min(1.0, float(available_stock)),
                        step=1.0
                    )

                    withdrawn_by = st.text_input(
                        "Withdrawn By (Person Receiving Material)",
                        placeholder="Enter person's full name"
                    )

                    purpose = st.text_area(
                        "Purpose (Optional)",
                        placeholder="Enter withdrawal purpose"
                    )

                    submitted = st.form_submit_button(
                        "Submit Withdrawal",
                        type="primary",
                        use_container_width=True
                    )

                if submitted:

                    if not withdrawn_by.strip():

                        st.error(
                            "Please enter the name of the person receiving the material."
                        )

                    elif withdraw_qty <= 0 or withdraw_qty > available_stock:

                        st.error("Invalid withdrawal quantity.")

                    else:

                        try:

                            payload = {
                                "materialCode": selected_code,
                                "quantity": withdraw_qty,
                                "withdrawnBy": withdrawn_by.strip(),
                                "purpose": purpose.strip()
                            }

                            response = requests.post(
                                API_URL,
                                json=payload,
                                timeout=30
                            )

                            response.raise_for_status()

                            result = response.json()

                            if result.get("status") == "success":

                                load_inventory.clear()

                                st.session_state["withdrawal_success"] = (
                                    f"Withdrawal successful! "
                                    f"Material: {result['materialName']} | "
                                    f"Recipient: {withdrawn_by.strip()} | "
                                    f"Withdrawn: {result['withdrawnQuantity']} | "
                                    f"Remaining stock: {result['remainingStock']}"
                                )

                                st.rerun()

                            else:

                                st.error(
                                    result.get("message", "Withdrawal failed.")
                                )

                        except Exception as e:

                            st.error(f"Withdrawal API Error: {e}")


# WITHDRAWAL HISTORY
elif menu == "Withdrawal History":

    st.title("Withdrawal History")

    st.caption("Complete record of material withdrawals.")

    if st.button("Refresh Withdrawal History"):
        st.rerun()

    try:

        history_df = load_history()

        if history_df.empty:

            st.info("No withdrawal records available yet.")

        else:

            st.metric(
                "Total Withdrawal Transactions",
                len(history_df)
            )

            st.dataframe(
                history_df,
                use_container_width=True,
                hide_index=True
            )

            csv = history_df.to_csv(index=False).encode("utf-8")

            st.download_button(
                "Download Withdrawal History CSV",
                data=csv,
                file_name="NKSTPP_Withdrawal_History.csv",
                mime="text/csv"
            )

    except Exception as e:

        st.error(f"Withdrawal History API Error: {e}")
