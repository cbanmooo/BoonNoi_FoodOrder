import pandas as pd
import streamlit as st
import os

# --- 1. ตั้งค่าหน้าเว็บ ---
st.set_page_config(page_title="ระบบสั่งอาหารพนักงาน", page_icon="🍱", layout="centered")

# --- 2. โหลดข้อมูล (ใช้ @st.cache_data เพื่อความรวดเร็ว) ---
@st.cache_data
def load_data():
    # ใช้ Relative path เพื่อให้รันบน Streamlit Cloud ได้
    food_df = pd.read_csv('foodlist.csv')
    man_df = pd.read_csv('manlist.csv')
    man_julabhorn_df = pd.read_csv('manlist_julabhorn.csv')
    man_aot_df = pd.read_csv('manlist_aot.csv')
    all_locate_df = pd.read_csv('all_locate.csv')
    
    # รวมรายชื่อพนักงาน
    man_seminar_df = pd.concat([man_df, man_julabhorn_df], ignore_index=True)
    return food_df, man_seminar_df, all_locate_df

food_df, man_seminar_df, all_locate_df = load_data()

# สร้าง Lookup Dictionary เมนูอาหาร
food_info = food_df.set_index('เมนูอาหาร').to_dict('index')

# --- 3. ส่วนหัวและระบบจัดการหน่วยงาน ---
st.title("🏢 ระบบจัดการหน่วยงานและสั่งอาหาร")

# จัดการหน่วยงาน (จำลอง Logic เดิมให้เข้ากับ UI ของ Streamlit)
st.subheader("1. เลือกหน่วยงาน")
col1, col2 = st.columns(2)

with col1:
    all_sites = ["โปรดเลือกหน่วยงาน"] + [f"{row['ชื่อไซต์งาน']} - {row['จังหวัด']}" for _, row in all_locate_df.iterrows()]
    selected_site_a = st.selectbox("กรุณาเลือกหน่วยงานหลัก:", all_sites)

# เก็บสถานะการเพิ่มหน่วยงานสมทบด้วย Session State
if 'show_site_b' not in st.session_state:
    st.session_state.show_site_b = False

# ฟังก์ชันสำหรับปุ่ม
def add_site_b():
    if selected_site_a != "โปรดเลือกหน่วยงาน":
        st.session_state.show_site_b = True
    else:
        st.warning("⚠️ โปรดเลือกหน่วยงานหลักก่อนครับ")

def skip_site_b():
    st.session_state.show_site_b = False

st.write("ต้องการเพิ่มหน่วยงานสมทบหรือไม่?")
col_btn1, col_btn2 = st.columns([1, 4])
with col_btn1:
    st.button("➕ เพิ่มหน่วยงาน", on_click=add_site_b)
with col_btn2:
    st.button("⏭️ ข้าม", on_click=skip_site_b)

with col2:
    if st.session_state.show_site_b:
        remaining_sites = ["เลือกหน่วยงานอื่นๆ"] + [s for s in all_sites[1:] if s != selected_site_a]
        st.selectbox("หน่วยงานสมทบ:", remaining_sites)

st.divider()

# --- 4. ส่วนเลือกลูกค้าและเมนูอาหาร ---
st.subheader("2. เลือกพนักงานและสั่งอาหาร")

# ดรอปลิสต์พนักงาน
employee_options = ["เลือกชื่อพนักงาน"] + [
    f"{row['ชื่อพนักงาน']} - {row['แผนก']}" for _, row in man_seminar_df.iterrows()
]
selected_employee = st.selectbox("👤 พนักงาน:", employee_options)

days = ['จันทร์', 'อังคาร', 'พุธ', 'พฤหัสบดี', 'ศุกร์']
menu_options = ["--- เลือกเมนู ---"] + sorted(food_df['เมนูอาหาร'].unique().tolist())

# เก็บข้อมูลออเดอร์
order_choices = {}

for day in days:
    st.write(f"**📅 {day}**")
    cols = st.columns([2, 1, 1])
    
    with cols[0]:
        selected_menu = st.selectbox(f"เมนูวัน{day}", menu_options, label_visibility="collapsed", key=f"menu_{day}")
        order_choices[day] = selected_menu
        
    with cols[1]:
        if selected_menu != "--- เลือกเมนู ---":
            st.info(f"🏪 ร้าน: {food_info[selected_menu]['ชื่อร้าน']}")
        else:
            st.write("🏪 ร้าน: -")
            
    with cols[2]:
        if selected_menu != "--- เลือกเมนู ---":
            st.success(f"💰 ราคา: {food_info[selected_menu]['ราคา']} บาท")
        else:
            st.write("💰 ราคา: 0 บาท")
            
st.divider()

# --- 5. ปุ่มบันทึกและระบบประมวลผล ---
if st.button("💾 บันทึกออเดอร์", type="primary", use_container_width=True):
    if selected_employee == "เลือกชื่อพนักงาน":
        st.error("❌ กรุณาเลือกชื่อพนักงานก่อนครับ")
    elif "--- เลือกเมนู ---" in order_choices.values():
        st.error("❌ กรุณาเลือกเมนูให้ครบทุกวัน")
    elif len(set(order_choices.values())) < 5:
        st.error("❌ ห้ามเลือกเมนูซ้ำกันในสัปดาห์")
    else:
        # คำนวณราคารวม
        total_price = sum([food_info[m]['ราคา'] for m in order_choices.values()])

        # เตรียมข้อมูลบันทึก
        new_order = {
            'พนักงาน-แผนก': [selected_employee],
            'วันจันทร์': [order_choices['จันทร์']],
            'วันอังคาร': [order_choices['อังคาร']],
            'วันพุธ': [order_choices['พุธ']],
            'วันพฤหัสบดี': [order_choices['พฤหัสบดี']],
            'วันศุกร์': [order_choices['ศุกร์']],
            'ราคารวม / บาท': [total_price]
        }
        df_new = pd.DataFrame(new_order)
        
        summary_file = 'summary.csv'
        try:
            df_existing = pd.read_csv(summary_file)
            df_final = pd.concat([df_existing, df_new], ignore_index=True)
        except FileNotFoundError:
            df_final = df_new

        df_final.to_csv(summary_file, index=False, encoding='utf-8-sig')

        # แจ้งเตือนและสรุปผล
        st.success("✅ บันทึกออเดอร์สำเร็จ!")
        
        st.write("### 🧾 สรุปรายการสั่งอาหาร")
        st.write(f"**พนักงาน:** {selected_employee}")
        
        # แสดงตารางสรุป
        summary_display = pd.DataFrame({
            "วัน": days,
            "รายการอาหาร": list(order_choices.values()),
            "ร้าน": [food_info[m]['ชื่อร้าน'] for m in order_choices.values()],
            "ราคา (บาท)": [food_info[m]['ราคา'] for m in order_choices.values()]
        })
        st.table(summary_display)
        
        st.metric(label="💰 ราคารวมสุทธิ", value=f"{total_price} บาท")
        st.caption("* ข้อมูลถูกบันทึกลงไฟล์ summary.csv เรียบร้อยแล้ว")