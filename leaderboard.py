import streamlit as st
import pandas as pd
import os
import altair as alt
import time
import asyncio
import requests

# --- Optional: BLE for SRAM AXS ---
try:
    from bleak import BleakClient, BleakScanner
except ImportError:
    st.warning("Bleak not installed – simulation will be used")
    BleakClient = None
    BleakScanner = None

# --- Fetch last registered user from n8n form ---
def get_last_registered_user():
    try:
        url = "https://n8n.janiswolf.com/form/09bcc6be-9bbc-42d0-b9ac-6b1c100199f5"
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()  # assuming JSON
        if isinstance(data, list) and len(data) > 0:
            last_entry = data[-1]
            username = last_entry.get("username") or last_entry.get("Fahrer") or last_entry.get("name")
            return username
        else:
            return None
    except Exception as e:
        st.warning(f"Could not fetch form data: {e}")
        return None

# --- Data file ---
DATA_FILE = "leaderboard.csv"

# Initialize CSV
if not os.path.exists(DATA_FILE):
    df = pd.DataFrame(columns=["Fahrer", "Max Watt", "Distanz (km)"])
    df.to_csv(DATA_FILE, index=False)

# Load CSV
leaderboard = pd.read_csv(DATA_FILE)
for col in ["Max Watt", "Distanz (km)"]:
    if col not in leaderboard.columns:
        leaderboard[col] = 0

st.set_page_config(page_title="Rennrad Leaderboard", layout="centered")
st.title("🚴 Rennrad-Challenge Leaderboard")

# --- Approximate distance ---
def estimate_distance(watt, weight_kg=75, duration_sec=1):
    speed_kmh = watt / (weight_kg * 2)
    distance_km = speed_kmh * (duration_sec / 3600)
    return distance_km

# --- Read power via BLE ---
async def get_power_from_ble(address):
    try:
        async with BleakClient(address) as client:
            UUID = "00002a63-0000-1000-8000-00805f9b34fb"
            data = await client.read_gatt_char(UUID)
            watt = int.from_bytes(data[2:4], byteorder='little', signed=True)
            return watt
    except Exception as e:
        st.error(f"Error reading crank: {e}")
        return 0

# --- Rider name input (default from form) ---
default_user = get_last_registered_user()
user = st.text_input("Fahrername eingeben:", value=default_user if default_user else "")

# --- Start challenge ---
if st.button("▶️ 5 Minuten Challenge starten"):
    if not user:
        st.error("Bitte Fahrername eingeben!")
    else:
        st.info(f"🚴 {user} fährt jetzt 5 Minuten...")
        max_watt = 0
        distance_total = 0.0
        duration_sec = 5 * 60
        times = []
        distances = []
        chart_placeholder = st.empty()

        # --- MAC address of SRAM AXS crank ---
        sram_address = "XX:XX:XX:XX:XX:XX"  # replace with your crank MAC

        for sec in range(duration_sec):
            # --- Read real-time watt ---
            if BleakClient:
                try:
                    watt = asyncio.run(get_power_from_ble(sram_address))
                except:
                    import random
                    watt = random.randint(150, 400)
            else:
                import random
                watt = random.randint(150, 400)

            if watt > max_watt:
                max_watt = watt

            # Calculate distance
            distance_total += estimate_distance(watt)
            times.append(sec)
            distances.append(distance_total)

            # Update live chart
            df_live = pd.DataFrame({"Sekunde": times, "Distanz (km)": distances})
            chart = alt.Chart(df_live).mark_line(color="blue").encode(
                x="Sekunde",
                y="Distanz (km)"
            ).properties(width=700, height=300)
            chart_placeholder.altair_chart(chart, use_container_width=True)

            time.sleep(0.05)

        # Save result
        new_row = pd.DataFrame([[user, max_watt, round(distance_total, 2)]],
                               columns=["Fahrer", "Max Watt", "Distanz (km)"])
        leaderboard = pd.concat([leaderboard, new_row], ignore_index=True)
        leaderboard.to_csv(DATA_FILE, index=False)

        st.success(f"✅ Challenge beendet: {user} Max Watt={max_watt} W, Distanz≈{round(distance_total,2)} km")

# --- Sort leaderboard by distance ---
leaderboard = leaderboard.sort_values(by="Distanz (km)", ascending=False).reset_index(drop=True)

st.subheader("🏆 Aktuelles Leaderboard (Top 5 nach Distanz)")
st.table(leaderboard.head(5))

# --- Top 5 bar chart ---
st.subheader("📊 Visualisierung Top 5 (Distanz)")
top5 = leaderboard.head(5)
if not top5.empty:
    chart2 = (
        alt.Chart(top5)
        .mark_bar(cornerRadius=6)
        .encode(
            x=alt.X("Distanz (km):Q", title="Distanz (km)"),
            y=alt.Y("Fahrer:N", sort="-x", title="Fahrer"),
            color=alt.Color("Fahrer:N", legend=None)
        )
        .properties(width=600, height=300)
    )
    st.altair_chart(chart2, use_container_width=True)
