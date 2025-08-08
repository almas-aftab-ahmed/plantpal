# plantpal.py
import streamlit as st
import sqlite3
import os
from datetime import datetime, date, timedelta
from PIL import Image
import uuid

# -------------------------
# Config & DB
# -------------------------
st.set_page_config(page_title="PlantPal 🌱", page_icon="🌿", layout="centered")

DB_PATH = "plantpal.db"
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    return conn

def init_db():
    conn = get_conn()
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS plants (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            species TEXT,
            interval_days INTEGER,
            last_watered TEXT,
            image_path TEXT,
            notes TEXT,
            created_at TEXT
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS journal (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plant_id INTEGER,
            entry TEXT,
            created_at TEXT,
            FOREIGN KEY (plant_id) REFERENCES plants(id) ON DELETE CASCADE
        )
    """)
    conn.commit()
    conn.close()

init_db()

# -------------------------
# Helper functions
# -------------------------
def save_image(file_uploader):
    if not file_uploader:
        return None
    try:
        img = Image.open(file_uploader)
        ext = file_uploader.name.split('.')[-1]
        filename = f"{uuid.uuid4().hex}.{ext}"
        path = os.path.join(UPLOAD_DIR, filename)
        img.save(path)
        return path
    except Exception:
        return None

def add_plant(name, species, interval_days, last_watered, image_file, notes):
    img_path = save_image(image_file)
    conn = get_conn()
    c = conn.cursor()
    c.execute(
        "INSERT INTO plants (name, species, interval_days, last_watered, image_path, notes, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (name, species, interval_days, last_watered.isoformat() if last_watered else None, img_path, notes, datetime.now().isoformat())
    )
    conn.commit()
    conn.close()

def get_plants():
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT id, name, species, interval_days, last_watered, image_path, notes, created_at FROM plants ORDER BY id DESC")
    rows = c.fetchall()
    conn.close()
    return rows

def update_last_watered(plant_id, new_date):
    conn = get_conn()
    c = conn.cursor()
    c.execute("UPDATE plants SET last_watered=? WHERE id=?", (new_date.isoformat(), plant_id))
    conn.commit()
    conn.close()

def delete_plant(plant_id):
    conn = get_conn()
    c = conn.cursor()
    # Remove image file if exists
    c.execute("SELECT image_path FROM plants WHERE id=?", (plant_id,))
    row = c.fetchone()
    if row and row[0]:
        try:
            os.remove(row[0])
        except Exception:
            pass
    c.execute("DELETE FROM journal WHERE plant_id=?", (plant_id,))
    c.execute("DELETE FROM plants WHERE id=?", (plant_id,))
    conn.commit()
    conn.close()

# Journal
def add_journal(plant_id, text):
    conn = get_conn()
    c = conn.cursor()
    c.execute("INSERT INTO journal (plant_id, entry, created_at) VALUES (?, ?, ?)", (plant_id, text, datetime.now().isoformat()))
    conn.commit()
    conn.close()

def get_journal(plant_id):
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT id, entry, created_at FROM journal WHERE plant_id=? ORDER BY id DESC", (plant_id,))
    rows = c.fetchall()
    conn.close()
    return rows

def delete_journal(entry_id):
    conn = get_conn()
    c = conn.cursor()
    c.execute("DELETE FROM journal WHERE id=?", (entry_id,))
    conn.commit()
    conn.close()

# -------------------------
# Cute CSS
# -------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;600&display=swap');
html, body, [class*="css"] {
    font-family: 'Poppins', sans-serif;
    background: linear-gradient(135deg,#f0fff4 0%, #fffef6 100%);
}
.header {
    text-align:center;
    margin-bottom: 8px;
}
.card {
    background: white;
    border-radius: 14px;
    padding: 12px;
    box-shadow: 0 6px 20px rgba(0,0,0,0.06);
    margin-bottom: 12px;
}
.small { font-size:12px; color:#666; }
.green-btn {
    background: linear-gradient(90deg,#b4f8c8,#e6ffe9);
    border-radius:10px;
    padding:6px 10px;
    font-weight:600;
}
</style>
""", unsafe_allow_html=True)

# -------------------------
# Layout
# -------------------------
st.markdown("<div class='header'><h1>PlantPal 🌱</h1><div style='font-size:14px'>Your adorable plant care buddy</div></div>", unsafe_allow_html=True)
page = st.sidebar.radio("Menu", ["Dashboard", "Add Plant", "All Plants", "Settings"])

# -------------------------
# Utility: watering status
# -------------------------
def needs_watering(last_watered_iso, interval_days):
    if not last_watered_iso:
        return True  # never watered — needs watering
    last = date.fromisoformat(last_watered_iso)
    return (date.today() - last).days >= interval_days

def days_until_next(last_watered_iso, interval_days):
    if not last_watered_iso:
        return 0
    last = date.fromisoformat(last_watered_iso)
    next_date = last + timedelta(days=interval_days)
    return (next_date - date.today()).days

# -------------------------
# Pages
# -------------------------
if page == "Dashboard":
    plants = get_plants()
    total = len(plants)
    needs = [p for p in plants if needs_watering(p[4], p[3])]
    st.markdown(f"### 🌿 Overview — {total} plant{'s' if total!=1 else ''}")
    st.write(f"**Plants needing water today:** {len(needs)}")
    st.write("---")

    # Quick cards for plants that need water
    if len(needs) == 0:
        st.success("All plants are happy and hydrated today! 🥳")
    else:
        for pid, name, species, interval, last_watered, img, notes, created in needs:
            with st.container():
                cols = st.columns([1,4,1])
                with cols[0]:
                    if img and os.path.exists(img):
                        cols[0].image(img, use_container_width=True)
                    else:
                        cols[0].markdown("🌱", unsafe_allow_html=True)
                with cols[1]:
                    st.markdown(f"**{name}** — *{species or 'Unknown species'}*")
                    last_str = last_watered if last_watered else "Never"
                    st.markdown(f"<div class='small'>Last watered: {last_str}</div>", unsafe_allow_html=True)
                    st.markdown(f"<div class='small'>Water every {interval} day(s)</div>", unsafe_allow_html=True)
                with cols[2]:
                    if st.button("💧 Water now", key=f"water_{pid}"):
                        update_last_watered(pid, date.today())
                        st.success(f"Watered {name}! 🌧️")
                        st.rerun()
    st.write("---")

    # Upcoming (not urgent)
    st.markdown("### ⏳ Coming up")
    upcoming = [p for p in plants if not needs_watering(p[4], p[3])]
    if upcoming:
        for pid, name, species, interval, last_watered, img, notes, created in upcoming:
            days = days_until_next(last_watered, interval)
            next_date = (date.fromisoformat(last_watered) + timedelta(days=interval)) if last_watered else date.today()
            st.markdown(f"- **{name}** — next watering in {days} day(s) ({next_date.strftime('%b %d, %Y')})")
    else:
        st.info("No upcoming waterings — nice and easy!")

elif page == "Add Plant":
    st.header("Add a new plant 🌼")
    with st.form("add_plant_form", clear_on_submit=True):
        name = st.text_input("Plant name", placeholder="e.g., Mint, Monstera")
        species = st.text_input("Species / Type (optional)", placeholder="e.g., Money Plant, Aloe Vera")
        interval = st.number_input("Watering interval (days)", min_value=1, max_value=365, value=7)
        last_watered = st.date_input("Last watered (optional)", value=None)
        # streamlit's date_input cannot be None on some versions — allow using checkbox
        if st.checkbox("I haven't watered this plant yet (leave blank)", value=False):
            last_watered = None
        image_file = st.file_uploader("Upload a plant photo (optional)", type=["png","jpg","jpeg","webp"])
        notes = st.text_area("Notes (optional) — care tips, location, etc.")
        submitted = st.form_submit_button("Add Plant 🌱")
        if submitted:
            if not name.strip():
                st.warning("Please give your plant a name 🥺")
            else:
                add_plant(name.strip(), species.strip(), int(interval), last_watered if isinstance(last_watered, date) else None, image_file, notes.strip())
                st.success(f"{name} added to PlantPal! 🌿")
                st.rerun()

elif page == "All Plants":
    st.header("All Plants 🌱📋")
    plants = get_plants()
    if not plants:
        st.info("No plants yet — go to Add Plant to add your green friend!")
    else:
        for pid, name, species, interval, last_watered, img, notes, created in plants:
            st.markdown('<div class="card">', unsafe_allow_html=True)
            cols = st.columns([1,3,2])
            with cols[0]:
                if img and os.path.exists(img):
                    cols[0].image(img, use_container_width=True)
                else:
                    cols[0].markdown("🌿", unsafe_allow_html=True)
            with cols[1]:
                st.markdown(f"### {name}  <span class='small'>• {species or 'Unknown'}</span>", unsafe_allow_html=True)
                st.markdown(f"<div class='small'>Water every **{interval}** day(s)</div>", unsafe_allow_html=True)
                last = last_watered if last_watered else "Never"
                st.markdown(f"<div class='small'>Last watered: {last}</div>", unsafe_allow_html=True)
                if notes:
                    st.markdown(f"**Notes:** {notes}")
                # Journal box
                with st.expander("Plant Journal ✍️"):
                    entries = get_journal(pid)
                    st.write("Add a short journal entry about growth, pests, or blooms.")
                    entry_text = st.text_area("Entry", key=f"entry_{pid}", height=80)
                    if st.button("Add entry", key=f"addentry_{pid}"):
                        if entry_text.strip():
                            add_journal(pid, entry_text.strip())
                            st.success("Journal entry added 🌸")
                            st.rerun()
                    if not entries:
                        st.info("No journal entries yet.")
                    else:
                        for eid, e_text, e_created in entries:
                            st.markdown(f"- {e_created.split('T')[0]} — {e_text}   ")
                            if st.button("Delete", key=f"delentry_{eid}"):
                                delete_journal(eid)
                                st.rerun()
            with cols[2]:
                need = needs_watering(last_watered, interval)
                if need:
                    st.markdown("**Needs water 💧**")
                else:
                    days = days_until_next(last_watered, interval)
                    st.markdown(f"Next in **{days}** day(s)")
                if st.button("💧 Water", key=f"water_{pid}"):
                    update_last_watered(pid, date.today())
                    st.success(f"You watered {name}! 🎉")
                    st.rerun()
                if st.button("🗑️ Delete plant", key=f"delete_{pid}"):
                    delete_plant(pid)
                    st.success(f"{name} removed 🌿")
                    st.rerun()
            st.markdown('</div>', unsafe_allow_html=True)

elif page == "Settings":
    st.header("Settings ⚙️")
    st.markdown("- Database: `plantpal.db` (SQLite file in app folder).")
    st.markdown(f"- Uploaded images folder: `{UPLOAD_DIR}/`")
    st.markdown("- Tip: To backup, copy the DB file and uploads folder.")
    if st.button("Reset (delete all plants & journals)"):
        conn = get_conn()
        c = conn.cursor()
        c.execute("DELETE FROM journal")
        c.execute("DELETE FROM plants")
        conn.commit()
        conn.close()
        # delete uploaded images
        for fname in os.listdir(UPLOAD_DIR):
            try:
                os.remove(os.path.join(UPLOAD_DIR, fname))
            except Exception:
                pass
        st.success("All data removed. Starting fresh 🌱")
        st.rerun()
