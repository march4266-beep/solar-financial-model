import streamlit as st
import pandas as pd
import numpy_financial as npf

# ตั้งค่าหน้าเว็บ
st.set_page_config(page_title="Solar Financial Model", layout="wide")
st.title("☀️ Solar Rooftop Financial Model & Loan Calculator")
st.write("อัปโหลดไฟล์ CSV ของคุณเพื่อคำนวณผลตอบแทนและตารางการผ่อนชำระสินเชื่อ")

# ส่วนแถบด้านข้าง (Sidebar) สำหรับกรอกตัวเลขสมมติฐาน
st.sidebar.header("⚙️ ตั้งค่าสินเชื่อ (Loan Parameters)")
system_cost = st.sidebar.number_input("มูลค่าระบบ (System Cost - THB)", min_value=0.0, value=15000000.0, step=100000.0)
down_payment_percent = st.sidebar.slider("เงินดาวน์ (%)", min_value=0, max_value=100, value=20) / 100
interest_rate = st.sidebar.number_input("อัตราดอกเบี้ยต่อปี (%)", min_value=0.0, value=5.0, step=0.1) / 100
loan_term = st.sidebar.number_input("ระยะเวลากู้ (ปี)", min_value=1, max_value=25, value=7, step=1)

# อัปโหลดไฟล์ CSV
uploaded_file = st.file_uploader("📂 อัปโหลดไฟล์ CSV (เช่น Test financial model - Saving.csv)", type=["csv"])

if uploaded_file is not None:
    try:
        # อ่านไฟล์ CSV โดยข้าม 3 บรรทัดแรก
        df = pd.read_csv(uploaded_file, skiprows=3)
        
        # คัดกรองเฉพาะข้อมูลแถวที่เป็นปี
        df_years = df[df['Year'].notna() & (df['Year'] != 'Year')].copy()
        df_years['Year'] = pd.to_numeric(df_years['Year'], errors='coerce')
        df_years = df_years.dropna(subset=['Year'])
        
        # คำนวณยอดเงินกู้และการผ่อนชำระ
        down_payment = system_cost * down_payment_percent
        loan_amount = system_cost - down_payment
        annual_payment = npf.pmt(interest_rate, loan_term, -loan_amount)
        
        principals, interests, balances, payments, down_payments = [], [], [], [], []
        balance = loan_amount
        
        for i, row in df_years.iterrows():
            year = row['Year']
            
            # จ่ายเงินดาวน์แค่ในปีที่ 1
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
                
        # นำข้อมูลที่คำนวณได้ใส่กลับเข้าไปใน DataFrame
        df_years['เงินดาวน์ (Down Payment)'] = down_payments
        df_years['ยอดเงินกู้ (Loan Amount)'] = [loan_amount if y == 1 else 0 for y in df_years['Year']]
        df_years['อัตราดอกเบี้ย (Interest Rate)'] = [f"{interest_rate*100:.1f}%" if y <= loan_term else "-" for y in df_years['Year']]
        df_years['จำนวนดอกเบี้ย (Interest Amount)'] = interests
        df_years['เงินต้นที่จ่าย (Principal Paid)'] = principals
        df_years['ยอดชำระต่อปี (Annual Payment)'] = payments
        df_years['ยอดหนี้คงเหลือ (Remaining Balance)'] = balances
        
        df_years['Saving \n(THB)'] = pd.to_numeric(df_years['Saving \n(THB)'], errors='coerce')
        df_years['กระแสเงินสดสุทธิ (Net Cash Flow)'] = df_years['Saving \n(THB)'] - df_years['ยอดชำระต่อปี (Annual Payment)'] - df_years['เงินดาวน์ (Down Payment)']
        
        # แสดงผลตารางบนหน้าเว็บ
        st.subheader("📊 ตารางผลลัพธ์ทางการเงิน (Financial Projection)")
        st.dataframe(df_years, use_container_width=True)
        
        # สร้างปุ่มสำหรับดาวน์โหลดไฟล์
        csv_data = df_years.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="📥 ดาวน์โหลดไฟล์ Excel/CSV",
            data=csv_data,
            file_name="Financial_Model_Calculated.csv",
            mime="text/csv"
        )
        
    except Exception as e:
        st.error(f"เกิดข้อผิดพลาดในการอ่านไฟล์ กรุณาตรวจสอบรูปแบบไฟล์ CSV ของคุณ: {e}")
else:
    st.info("กรุณาอัปโหลดไฟล์ CSV เพื่อเริ่มต้นการคำนวณ")