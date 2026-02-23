import streamlit as st
import pandas as pd
import numpy_financial as npf

# ตั้งค่าหน้าเว็บ
st.set_page_config(page_title="Solar Financial Model", layout="wide")
st.title("☀️ Solar Rooftop Financial Model & Loan Calculator")
st.write("อัปโหลดไฟล์ CSV (Sales Template) เพื่อประเมินกระแสเงินสดและตารางการผ่อนชำระ")

# ส่วนแถบด้านข้าง (Sidebar)
st.sidebar.header("⚙️ ตั้งค่าสินเชื่อ (Loan Parameters)")
# ใส่ format="%.2f" ให้ตัวเลขกรอกง่ายและมีทศนิยม
system_cost = st.sidebar.number_input("มูลค่าระบบ (System Cost - ฿)", min_value=0.0, value=15000000.0, step=100000.0, format="%.2f")
down_payment_percent = st.sidebar.slider("เงินดาวน์ (%)", min_value=0, max_value=100, value=20) / 100
interest_rate = st.sidebar.number_input("อัตราดอกเบี้ยต่อปี (%)", min_value=0.0, value=5.0, step=0.1, format="%.2f") / 100
loan_term = st.sidebar.number_input("ระยะเวลากู้ (ปี)", min_value=1, max_value=25, value=7, step=1)

uploaded_file = st.file_uploader("📂 อัปโหลดไฟล์ CSV จากเซลล์", type=["csv"])

if uploaded_file is not None:
    try:
        # อ่านไฟล์ CSV
        df = pd.read_csv(uploaded_file)
        if 'Year' not in df.columns:
            uploaded_file.seek(0)
            df = pd.read_csv(uploaded_file, skiprows=3)
            
        # ค้นหาคอลัมน์ที่เกี่ยวกับยอดประหยัดไฟ (Saving)
        saving_col_matches = [col for col in df.columns if 'saving' in col.lower() or 'ประหยัด' in col]
        if not saving_col_matches:
            st.error("❌ ไม่พบคอลัมน์ที่ระบุยอดประหยัดไฟ (Saving) ในไฟล์ CSV")
            st.stop()
        saving_col = saving_col_matches[0]
        
        # จัดการข้อมูลคอลัมน์ Year
        df_years = df[df['Year'].notna() & (df['Year'] != 'Year')].copy()
        df_years['Year'] = pd.to_numeric(df_years['Year'], errors='coerce')
        df_years = df_years.dropna(subset=['Year']).reset_index(drop=True)
        
        # แก้ปัญหาตัวเลข Saving ไม่ขึ้น (ลบลูกน้ำออกและแปลงเป็นตัวเลข)
        df_years['ยอดประหยัดไฟ (Saving)'] = pd.to_numeric(df_years[saving_col].astype(str).str.replace(',', ''), errors='coerce').fillna(0)
        
        # คำนวณสินเชื่อ
        down_payment = system_cost * down_payment_percent
        loan_amount = system_cost - down_payment
        annual_payment = npf.pmt(interest_rate, loan_term, -loan_amount) if loan_term > 0 else 0
        
        principals, interests, balances, payments, down_payments = [], [], [], [], []
        balance = loan_amount
        
        for i, row in df_years.iterrows():
            year = row['Year']
            down_payments.append(down_payment if year == 1 else 0)
                
            if year <= loan_term:
                interest = balance * interest_rate
                principal = annual_payment - interest
                balance -= principal
                interests.append(interest)
                principals.append(principal)
                balances.append(balance)
                payments.append(annual_payment)
            else:
                interests.append(0)
                principals.append(0)
                balances.append(0)
                payments.append(0)
                
        # สร้างคอลัมน์เก็บข้อมูลทางการเงิน (เก็บเป็นตัวเลขดิบๆ เพื่อให้คำนวณต่อได้)
        df_years['เงินดาวน์ (Down Payment)'] = down_payments
        df_years['ยอดเงินกู้ (Loan Amount)'] = [loan_amount if y == 1 else 0 for y in df_years['Year']]
        df_years['อัตราดอกเบี้ย (Interest Rate)'] = [interest_rate if y <= loan_term else 0 for y in df_years['Year']]
        df_years['จำนวนดอกเบี้ย (Interest Amount)'] = interests
        df_years['เงินต้นที่จ่าย (Principal Paid)'] = principals
        df_years['ยอดชำระต่อปี (Annual Payment)'] = payments
        df_years['ยอดหนี้คงเหลือ (Remaining Balance)'] = balances
        
        # คำนวณ Net Cash Flow
        df_years['กระแสเงินสดสุทธิ (Net Cash Flow)'] = df_years['ยอดประหยัดไฟ (Saving)'] - df_years['ยอดชำระต่อปี (Annual Payment)'] - df_years['เงินดาวน์ (Down Payment)']
        
        # --- กราฟแท่ง ---
        st.subheader("📈 กราฟเปรียบเทียบยอดประหยัดไฟ และ ภาระผ่อนชำระรายปี")
        chart_data = pd.DataFrame({
            'Year': df_years['Year'].astype(int),
            'ยอดประหยัดไฟ (Saving)': df_years['ยอดประหยัดไฟ (Saving)'],
            'ยอดผ่อนชำระและเงินดาวน์ (Expenses)': df_years['ยอดชำระต่อปี (Annual Payment)'] + df_years['เงินดาวน์ (Down Payment)']
        }).set_index('Year')
        st.bar_chart(chart_data, color=["#2E86C1", "#E74C3C"])
        
        # --- ตารางแสดงผล ---
        st.subheader("📊 ตารางผลลัพธ์ทางการเงิน (Financial Projection)")
        
        # เลือกเฉพาะคอลัมน์สำคัญมาโชว์ในตารางให้ดูสะอาดตา
        cols_to_show = [
            'Year',
            'ยอดประหยัดไฟ (Saving)',
            'ยอดเงินกู้ (Loan Amount)',
            'เงินดาวน์ (Down Payment)',
            'อัตราดอกเบี้ย (Interest Rate)',
            'จำนวนดอกเบี้ย (Interest Amount)',
            'เงินต้นที่จ่าย (Principal Paid)',
            'ยอดชำระต่อปี (Annual Payment)',
            'ยอดหนี้คงเหลือ (Remaining Balance)',
            'กระแสเงินสดสุทธิ (Net Cash Flow)'
        ]
        
        df_display = df_years[cols_to_show].copy()
        df_display['Year'] = df_display['Year'].astype(int)
        
        # ใส่รูปแบบตัวเลข (Format) สกุลเงิน ทศนิยม 2 ตำแหน่ง และเปอร์เซ็นต์
        format_dict = {
            'ยอดประหยัดไฟ (Saving)': '฿{:,.2f}',
            'ยอดเงินกู้ (Loan Amount)': '฿{:,.2f}',
            'เงินดาวน์ (Down Payment)': '฿{:,.2f}',
            'จำนวนดอกเบี้ย (Interest Amount)': '฿{:,.2f}',
            'เงินต้นที่จ่าย (Principal Paid)': '฿{:,.2f}',
            'ยอดชำระต่อปี (Annual Payment)': '฿{:,.2f}',
            'ยอดหนี้คงเหลือ (Remaining Balance)': '฿{:,.2f}',
            'กระแสเงินสดสุทธิ (Net Cash Flow)': '฿{:,.2f}',
            'อัตราดอกเบี้ย (Interest Rate)': '{:.1%}'
        }
        
        # แสดงตารางพร้อม Format
        st.dataframe(df_display.style.format(format_dict), use_container_width=True)
        
        # ฟังก์ชันดาวน์โหลด (ใช้ utf-8-sig เพื่อให้เปิดใน Excel ภาษาไทยแล้วฟอนต์ไม่เพี้ยน)
        csv_data = df_display.to_csv(index=False).encode('utf-8-sig')
        st.download_button(
            label="📥 ดาวน์โหลดไฟล์ Excel/CSV ผลลัพธ์",
            data=csv_data,
            file_name="Calculated_Solar_Financial_Model.csv",
            mime="text/csv"
        )
        
    except Exception as e:
        st.error(f"เกิดข้อผิดพลาด: {e}")
else:
    st.info("กรุณาอัปโหลดไฟล์ CSV เพื่อเริ่มต้นการคำนวณ")
