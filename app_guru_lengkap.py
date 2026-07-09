import streamlit as st
import pypdf
import io
import google.generativeai as genai
from google.api_core.exceptions import ResourceExhausted
from fpdf import FPDF

st.set_page_config(
    page_title="Asisten Guru Kelas 5 SD - Otomatis AI",
    page_icon="🎒",
    layout="wide"
)

# FUNGSI PEMBUAT PDF VERSI SAPU BERSIH (ANTI-SENSITIF & ANTI-CRASH)
def buat_pdf(teks_konten, nama_file_pdf):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)
    
    # Menggunakan font Courier (sangat stabil untuk format soal)
    pdf.set_font("Courier", size=10)
    
    lines = teks_konten.split('\n')
    for line in lines:
        # 1. Bersihkan karakter tab (\t) dan spasi liar di ujung baris yang bikin FPDF crash
        clean_line = line.replace('\t', '    ').replace('**', '').replace('*', '').replace('`', '').replace('#', '')
        
        # 2. Potong spasi kosong di awal dan di akhir baris
        clean_line = clean_line.strip()
        
        # 3. Antisipasi jika ada garis simbol panjang (seperti ===== atau -----)
        if len(clean_line) > 40 and len(set(clean_line)) == 1:
            clean_line = clean_line[:40]
            
        # 4. Ubah format enkripsi agar teks bahasa Indonesia aman dibaca
        clean_line = clean_line.encode('latin-1', 'ignore').decode('latin-1')
        
        # Jika setelah dibersihkan barisnya menjadi kosong, beri jarak vertikal (Enter)
        if not clean_line:
            pdf.ln(4)
        else:
            # 5. Ekstra aman: Batasi panjang teks maksimal 80 karakter per baris sebelum masuk ke multi_cell
            # Ini taktik pamungkas agar FPDF tidak pernah kehabisan ruang horizontal
            if len(clean_line) > 80:
                # Pecah baris panjang menjadi beberapa baris pendek secara otomatis
                for i in range(0, len(clean_line), 80):
                    sub_line = clean_line[i:i+80].strip()
                    if sub_line:
                        pdf.multi_cell(0, 5, sub_line)
            else:
                pdf.multi_cell(0, 5, clean_line)
            
    # Mengonversi output ke format bytes murni untuk Streamlit
    pdf_output = pdf.output()
    return bytes(pdf_output)

# Tampilan CSS Modern
st.markdown("""
<style>
    .main-title { font-size: 32px; font-weight: bold; color: #2E5B88; text-align: center; margin-bottom: 5px; }
    .subtitle { font-size: 16px; color: #555555; text-align: center; margin-bottom: 25px; }
    .section-header { font-size: 22px; font-weight: bold; color: #2E5B88; border-left: 5px solid #4A90E2; padding-left: 10px; margin-top: 20px; margin-bottom: 15px; }
    .card { background-color: #F4F7FA; padding: 20px; border-radius: 10px; border: 1px solid #E1E8ED; margin-bottom: 15px; }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-title">🎒 Asisten Guru Kelas 5 - Bedah Buku AI</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitle">Aplikasi Otomatis Pembuat Rangkuman & Bank Soal Berbasis AI Google Gemini</div>', unsafe_allow_html=True)

# Informasi Sidebar
st.sidebar.header("⚙️ Informasi Aplikasi")
st.sidebar.info(
    "Aplikasi ini menggunakan teknologi AI secara otomatis. "
    "Guru hanya perlu mengunggah buku materi pelajaran format PDF di sebelah kanan."
)

# MENGAMBIL API KEY SECARA OTOMATIS DAN RAHASIA DARI SERVER STREAMLIT
try:
    api_key = st.secrets["GEMINI_API_KEY"]
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel('gemini-2.5-flash')
    
    # UPLOAD BUKU PELAJARAN (PDF)
    uploaded_file = st.file_uploader("📁 Langkah 1: Upload Buku Pelajaran Kelas 5 (Format .pdf)", type=["pdf"])

    if uploaded_file is not None:
        file_name = uploaded_file.name
        
        # Proses Membaca Teks PDF Langsung
        with st.spinner("Sedang membaca teks dari buku PDF Anda..."):
            pdf_reader = pypdf.PdfReader(io.BytesIO(uploaded_file.read()))
            full_text = ""
            max_pages = len(pdf_reader.pages)
            for page_num in range(max_pages):
                page_text = pdf_reader.pages[page_num].extract_text()
                if page_text:
                    full_text += page_text
        
        st.success(f"✔️ Berhasil mengekstrak materi dari file: **{file_name}** ({max_pages} Halaman).")
        
        # MENU UTAMA TAB
        tab_summary, tab_quiz, tab_remedial = st.tabs([
            "📌 1. Hasil Rangkuman Per BAB", 
            "📝 2. Bank Soal Otomatis (Kunci Jawaban di Bawah)", 
            "🎯 3. Paket Remedial & Pengayaan"
        ])
        
        # TAB 1: RANGKUMAN
        with tab_summary:
            st.markdown('<div class="section-header">📖 Rangkuman Hasil Bedah Buku oleh AI</div>', unsafe_allow_html=True)
            if st.button("✨ Jalankan AI: Buat Rangkuman per BAB"):
                with st.spinner("AI sedang membedah materi dan menyusun rangkuman..."):
                    try:
                        prompt = f"Berdasarkan materi buku pelajaran SD kelas 5 berikut, pisahkan isi materi menjadi BAB-BAB yang jelas dan buatkan rangkuman esensial yang mudah dipahami anak SD untuk masing-masing BAB tersebut:\n\n{full_text[:120000]}"
                        response = model.generate_content(prompt)
                        st.markdown(f'<div class="card">{response.text}</div>', unsafe_allow_html=True)
                        
                        # Tombol Download PDF
                        pdf_data = buat_pdf(response.text, "Rangkuman_Buku_Kelas5.pdf")
                        st.download_button("📥 Download Hasil Rangkuman (PDF)", data=pdf_data, file_name="Rangkuman_Buku_Kelas5.pdf", mime="application/pdf")
                    except ResourceExhausted:
                        st.error("⏳ Server Google sedang sibuk atau kuota gratis menit ini habis. Mohon tunggu sekitar 1 menit sebelum mengklik tombol ini lagi.")

        # TAB 2: BANK SOAL (KUNCI DI BAWAH)
        with tab_quiz:
            st.markdown('<div class="section-header">📝 Pembuatan Bank Soal Otomatis</div>', unsafe_allow_html=True)
            if st.button("🚀 Jalankan AI: Generate Bank Soal Lengkap"):
                with st.spinner("AI sedang merumuskan Soal..."):
                    try:
                        prompt = (
                            f"Berdasarkan materi buku SD kelas 5 ini, buatkan bank soal lengkap dengan rincian berikut.\n\n"
                            f"ATURAN FORMAT STRUKTUR DOKUMEN:\n"
                            f"1. Bagian Pertama: Tuliskan terlebih dahulu semua soal yang terdiri dari 30 soal pilihan ganda (beserta pilihan A,B,C,D), "
                            f"10 soal isian singkat, dan 5 soal uraian/essai beserta pedoman penskoran guru. "
                            f"Jangan selipkan jawaban apapun di bagian soal ini.\n"
                            f"2. Bagian Kedua (Paling Bawah Dokumen): Buat pembatas bertuliskan '=== KUNCI JAWABAN ==='. "
                            f"Lalu tampilkan semua kunci jawaban lengkap secara berurutan mulai dari kunci jawaban pilihan ganda, isian singkat, hingga uraian.\n\n"
                            f"Sesuaikan bahasanya untuk anak kelas 5 SD:\n\n{full_text[:120000]}"
                        )
                        response = model.generate_content(prompt)
                        st.markdown(f'<div class="card">{response.text}</div>', unsafe_allow_html=True)
                        
                        # Tombol Download PDF
                        pdf_data = buat_pdf(response.text, "Bank_Soal_Lengkap_Kelas5.pdf")
                        st.download_button("📥 Download Bank Soal Lengkap (PDF)", data=pdf_data, file_name="Bank_Soal_Lengkap_Kelas5.pdf", mime="application/pdf")
                    except ResourceExhausted:
                        st.error("⏳ Server Google sedang sibuk atau kuota gratis menit ini habis. Mohon tunggu sekitar 1 menit sebelum mengklik tombol ini lagi.")

        # TAB 3: REMEDIAL & PENGAYAAN
        with tab_remedial:
            st.markdown('<div class="section-header">🎯 Soal Referensi Remedial & Pengayaan</div>', unsafe_allow_html=True)
            if st.button("🔍 Jalankan AI: Buat Soal Remedial & Pengayaan"):
                with st.spinner("AI sedang merancang program diferensiasi..."):
                    try:
                        prompt = f"Berdasarkan materi buku SD kelas 5 ini, buatkan referensi soal program remedial (soal pemahaman dasar/mudah) dan soal program pengayaan (soal tantangan bernalar tinggi/HOTS) masing-masing minimal 5 soal untuk kebutuhan remedial dan pengayaan siswa kelas 5 SD. Berikan kunci jawaban di bagian paling bawah setelah semua soal selesai dibuat:\n\n{full_text[:120000]}"
                        response = model.generate_content(prompt)
                        st.markdown(f'<div class="card">{response.text}</div>', unsafe_allow_html=True)
                        
                        # Tombol Download PDF
                        pdf_data = buat_pdf(response.text, "Remedial_Pengayaan_Kelas5.pdf")
                        st.download_button("📥 Download Paket Remedial Pengayaan (PDF)", data=pdf_data, file_name="Remedial_Pengayaan_Kelas5.pdf", mime="application/pdf")
                    except ResourceExhausted:
                        st.error("⏳ Server Google sedang sibuk atau kuota gratis menit ini habis. Mohon tunggu sekitar 1 menit sebelum mengklik tombol ini lagi.")
    else:
        st.info("👋 Selamat Datang, Guru Hebat! Silakan unggah file buku pelajaran kelas 5 format .pdf di atas untuk membedah halaman materi.")

except KeyError:
    st.error("⚠️ Sistem Keamanan: 'GEMINI_API_KEY' belum dikonfigurasi di server Streamlit Cloud. Silakan atur di bagian Settings aplikasi Anda.")
