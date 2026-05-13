import pandas as pd
import os
from sqlalchemy import create_engine
from dotenv import load_dotenv  

load_dotenv()

USER = os.getenv("DB_USER")
PASSWORD = os.getenv("DB_PASS")
HOST = os.getenv("DB_HOST")
DATABASE = os.getenv("DB_NAME")
PORT = os.getenv("DB_PORT")

# Membuat mesin koneksi (Connection String)
connection_string = f'postgresql://{USER}:{PASSWORD}@{HOST}:{PORT}/{DATABASE}'
engine = create_engine(connection_string)

# ==========================================
# TAHAP A: MENARIK DATA (PULL DATA)
# ==========================================
print("Memulai koneksi ke PostgreSQL dan menjalankan query...")

# Kita masukkan query SQL panjang yang sudah kamu buat sebelumnya ke dalam variabel
sql_query = """
WITH LaporanHarian AS (
    SELECT 
        DATE(o.order_purchase_timestamp) AS tanggal_transaksi,
        COUNT(DISTINCT c.customer_unique_id) AS daily_active_users,
        SUM(p.payment_value) AS daily_revenue
    FROM 
        orders o
    JOIN 
        customer c ON o.customer_id = c.customer_id
    JOIN 
        order_payment p ON o.order_id = p.order_id
    WHERE 
        o.order_status = 'delivered'
    GROUP BY 
        DATE(o.order_purchase_timestamp)
)
SELECT 
    tanggal_transaksi,
    daily_active_users,
    daily_revenue,
    SUM(daily_revenue) OVER (ORDER BY tanggal_transaksi) AS cumulative_revenue
FROM 
    LaporanHarian
ORDER BY 
    tanggal_transaksi;
"""

# Menjalankan query dan menyimpannya langsung menjadi Pandas DataFrame
df = pd.read_sql_query(sql_query, engine)
print("Data berhasil ditarik! Jumlah baris data:", len(df))

# ==========================================
# TAHAP B: PEMBERSIHAN DATA (DATA CLEANING)
# ==========================================
print("Memulai pembersihan data...")

# 1. Menangani Nilai Kosong (NULL/NaN)
# Jika ada hari di mana tidak ada pendapatan, ubah nilai kosong tersebut menjadi angka 0
df.fillna(0, inplace=True)

# 2. Merapikan Format Tanggal
# Memastikan kolom tanggal berformat teks 'YYYY-MM-DD' yang bersih. 
# Ini sangat penting agar Google Sheets tidak bingung membaca format tanggalnya nanti.
df['tanggal_transaksi'] = pd.to_datetime(df['tanggal_transaksi']).dt.strftime('%Y-%m-%d')

# 3. Merapikan Angka Desimal
# Kolom uang (revenue) mungkin memiliki banyak angka di belakang koma saat dihitung oleh SQL.
# Kita bulatkan menjadi tepat 2 angka di belakang koma.
df['daily_revenue'] = df['daily_revenue'].round(2)
df['cumulative_revenue'] = df['cumulative_revenue'].round(2)

# ==========================================
# PREVIEW HASIL
# ==========================================
print("\n=== HASIL 5 BARIS PERTAMA (SIAP DIKIRIM KE GOOGLE SHEETS) ===")
print(df.head())

# ==========================================
import gspread
from gspread_dataframe import set_with_dataframe

# 1. Menghubungkan Python dengan 'Robot' Google menggunakan file JSON
print("Menghubungkan ke Google Cloud...")
gc = gspread.service_account(filename='credentials.json')

# 2. Membuka Google Sheets tujuan (GANTI URL DI BAWAH INI DENGAN URL SHEET-MU)
url_sheet = 'https://docs.google.com/spreadsheets/d/1WK3iu5lrFBydY47-upOl-M7VLd7ec5znUNMTs249gPI/edit?usp=sharing'
sh = gc.open_by_url(url_sheet)

# 3. Memilih halaman pertama di dalam file tersebut
worksheet = sh.worksheet("Data_Mentah")

# 4. (Opsional tapi penting) Menghapus data lama di sheet agar tidak tumpang tindih
print("Membersihkan data lama di Spreadsheet...")
worksheet.clear()

# 5. Mendorong (Push) Pandas DataFrame (df) langsung ke Google Sheets!
print("Mendorong data baru ke Google Sheets...")
set_with_dataframe(worksheet, df)

print("SUKSES! Silakan cek file Google Sheets-mu sekarang.")