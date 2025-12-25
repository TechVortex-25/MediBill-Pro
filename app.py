import streamlit as st
import pandas as pd

# ---------------- PAGE CONFIG ----------------
st.set_page_config(page_title="MediBill Pro", layout="wide")
st.title("💊 MediBill Pro")

# ---------------- LOAD EXCEL ----------------
@st.cache_data
def load_data():
    df = pd.read_excel("medicines.xlsx", engine="openpyxl")
    df.columns = df.columns.str.strip().str.lower()
    return df

try:
    df = load_data()
except Exception:
    st.error("❌ medicines.xlsx not found or invalid")
    st.stop()

# ---------------- PRICE CALC ----------------
df["price_per_tablet"] = df["mrp_per_strip"] / df["tablets_per_strip"]

# ---------------- SESSION STATE ----------------
st.session_state.setdefault("bill", [])
st.session_state.setdefault("total", 0.0)
st.session_state.setdefault("last_key", None)
st.session_state.setdefault("selected", None)

# ---------------- MODE ----------------
mode = st.radio(
    "Mode",
    ["Normal Mode", "Doctor Mode (Fast)"],
    horizontal=True
)

# ================= ADD MEDICINE FEATURE =================
def add_medicine(name, mrp, tablets, repeat):
    df_new = pd.DataFrame([{
        "medicine_name": name,
        "mrp_per_strip": mrp,
        "tablets_per_strip": tablets,
        "doctor_repeat": repeat
    }])

    df_existing = pd.read_excel("medicines.xlsx", engine="openpyxl")
    df_updated = pd.concat([df_existing, df_new], ignore_index=True)
    df_updated.to_excel("medicines.xlsx", index=False)

# ---------------- ADMIN SECTION ----------------
st.divider()
with st.expander("➕ Add New Medicine (Admin Only)"):
    name = st.text_input("Medicine Name")
    mrp = st.number_input("MRP per Strip", min_value=1.0, step=1.0)
    tablets = st.number_input("Tablets per Strip", min_value=1, step=1)
    repeat = st.selectbox("Doctor Repeat", ["YES", "NO"])

    if st.button("Save Medicine"):
        if name and mrp and tablets:
            add_medicine(name, mrp, tablets, repeat)
            st.success("✅ Medicine added successfully")
            st.cache_data.clear()
            
        else:
            st.warning("Fill all fields")

# ================= AUTO ADD FUNCTION =================
def auto_add_to_bill():
    med = st.session_state.selected
    strips = st.session_state.strips
    loose = st.session_state.loose

    tablets_per_strip = int(med["tablets_per_strip"])
    rate = med["price_per_tablet"]

    total_tablets = strips * tablets_per_strip + loose

    if total_tablets <= 0:
        return

    key = (med["medicine_name"], strips, loose)

    if st.session_state.last_key == key:
        return

    amount = total_tablets * rate

    st.session_state.bill.append(
        (
            med["medicine_name"],
            f"{strips} strips + {loose} tablets",
            round(amount, 2)
        )
    )

    st.session_state.total += amount
    st.session_state.last_key = key

# ================= DOCTOR MODE =================
if mode == "Doctor Mode (Fast)":

    st.subheader("🩺 Doctor Mode – Zero Click Billing")

    if "doctor_repeat" in df.columns:
        df_doc = df[df["doctor_repeat"].astype(str).str.upper() == "YES"]
    else:
        df_doc = df

    cols = st.columns(4)
    for i, (_, row) in enumerate(df_doc.iterrows()):
        with cols[i % 4]:
            if st.button(row["medicine_name"], use_container_width=True):
                st.session_state.selected = row
                st.session_state.strips = 0
                st.session_state.loose = 0
                st.session_state.last_key = None

    if st.session_state.selected is not None:
        med = st.session_state.selected
        tablets_per_strip = int(med["tablets_per_strip"])

        st.divider()
        st.subheader(f"Selected: {med['medicine_name']}")

        c1, c2 = st.columns(2)
        with c1:
            st.selectbox(
                "Strips",
                range(0, 11),
                key="strips",
                on_change=auto_add_to_bill
            )
        with c2:
            st.selectbox(
                "Loose Tablets",
                range(0, tablets_per_strip),
                key="loose",
                on_change=auto_add_to_bill
            )

# ================= NORMAL MODE =================
else:
    st.subheader("🧾 Normal Mode")

    med_name = st.selectbox("Select Medicine", df["medicine_name"].tolist())
    med = df[df["medicine_name"] == med_name].iloc[0]

    qty = st.selectbox("Tablets Quantity", range(1, 101))
    amount = qty * med["price_per_tablet"]

    if st.button("Add to Bill"):
        st.session_state.bill.append(
            (med_name, f"{qty} tablets", round(amount, 2))
        )
        st.session_state.total += amount

# ---------------- BILL SUMMARY ----------------
st.divider()
st.subheader("🧮 Bill Summary")

if st.session_state.bill:
    bill_df = pd.DataFrame(
        st.session_state.bill,
        columns=["Medicine", "Quantity", "Amount (₹)"]
    )
    st.table(bill_df)

    st.metric("TOTAL", f"₹ {round(st.session_state.total, 2)}")

    if st.button("🧹 Clear Bill"):
        st.session_state.bill = []
        st.session_state.total = 0.0
        st.session_state.last_key = None
else:
    st.info("No medicines added yet")
