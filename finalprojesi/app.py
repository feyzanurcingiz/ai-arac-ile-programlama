import os
import tempfile
import streamlit as st
from pdf_isleyici import pdf_oku_ve_temizle
from ai_motoru import ders_ozeti_cikar, quiz_olustur, asistana_sor

st.set_page_config(
    page_title="Ders Notu ve Quiz Asistanı",
    page_icon="📚",
    layout="wide",
)

st.title("📚 Yapay Zeka Destekli Ders Notu ve Quiz Asistanı")
st.caption("PDF ders notunu yükle, özet çıkar, interaktif quiz çöz ve sadece not içeriğine göre soru sor.")

if "ders_metni" not in st.session_state:
    st.session_state.ders_metni = ""
if "sayfa_sayisi" not in st.session_state:
    st.session_state.sayfa_sayisi = 0
if "ozet_metni" not in st.session_state:
    st.session_state.ozet_metni = ""
if "quiz_sorulari" not in st.session_state:
    st.session_state.quiz_sorulari = []
if "quiz_degerlendirildi" not in st.session_state:
    st.session_state.quiz_degerlendirildi = False
if "sohbet_gecmisi" not in st.session_state:
    st.session_state.sohbet_gecmisi = []

with st.sidebar:
    st.header("⚙️ Ayarlar ve Dosya")
    api_key = st.text_input(
        "Gemini API Anahtarı",
        type="password",
        placeholder="Yeni API anahtarını buraya yapıştır",
    )

    yuklenen_pdf = st.file_uploader("Ders Notu PDF'i Yükle", type=["pdf"])

    if yuklenen_pdf is not None:
        if st.button("📄 PDF'i Oku ve Hazırla", use_container_width=True):
            try:
                with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as gecici_dosya:
                    gecici_dosya.write(yuklenen_pdf.getvalue())
                    gecici_yol = gecici_dosya.name

                metin, sayfa_sayisi = pdf_oku_ve_temizle(gecici_yol)
                os.remove(gecici_yol)

                if not metin:
                    st.error("PDF içinde okunabilir metin bulunamadı.")
                else:
                    st.session_state.ders_metni = metin
                    st.session_state.sayfa_sayisi = sayfa_sayisi
                    st.session_state.ozet_metni = ""
                    st.session_state.quiz_sorulari = []
                    st.session_state.quiz_degerlendirildi = False
                    st.session_state.sohbet_gecmisi = []
                    st.success(f"Hazır! {sayfa_sayisi} sayfa ({len(metin)} karakter) okundu.")
            except Exception as e:
                st.error(f"PDF okuma hatası: {e}")

    if st.session_state.ders_metni:
        st.info(
            f"**Yüklü Not:** {st.session_state.sayfa_sayisi} sayfa | "
            f"{len(st.session_state.ders_metni)} karakter"
        )

if not st.session_state.ders_metni:
    st.info("👈 Başlamak için sol menüden API anahtarını gir, bir PDF yükle ve 'PDF'i Oku ve Hazırla' butonuna bas.")
    st.stop()

sekme_ozet, sekme_quiz, sekme_soru = st.tabs([
    "📝 1. Ders Özeti",
    "🧠 2. Kendini Test Et (Quiz)",
    "💬 3. Asistana Sor",
])

with sekme_ozet:
    st.subheader("Otomatik Ders Özeti")
    col1, col2 = st.columns([2, 1])
    with col1:
        detay_seviyesi = st.radio(
            "Özet Türü Seç:",
            ["Detaylı Sınav Özeti", "Kısa Özet"],
            horizontal=True,
        )
    with col2:
        ozet_buton = st.button("✨ Özeti Oluştur", use_container_width=True, type="primary")

    if ozet_buton:
        try:
            with st.spinner("Ders notu analiz edilip özetleniyor..."):
                st.session_state.ozet_metni = ders_ozeti_cikar(
                    api_key, st.session_state.ders_metni, detay_seviyesi
                )
        except Exception as e:
            st.error(f"Özet oluşturulurken hata oluştu: {e}")

    if st.session_state.ozet_metni:
        st.markdown(st.session_state.ozet_metni)
        st.download_button(
            label="📥 Özeti İndir (.txt)",
            data=st.session_state.ozet_metni,
            file_name="ders_ozeti.txt",
            mime="text/plain",
        )

with sekme_quiz:
    st.subheader("Çoktan Seçmeli Test (JSON Çıktılı)")
    c1, c2, c3 = st.columns([1, 1, 1])
    with c1:
        soru_sayisi = st.selectbox("Soru Sayısı", [3, 5, 10], index=1)
    with c2:
        zorluk = st.selectbox("Zorluk Seviyesi", ["Kolay", "Orta", "Zor"], index=1)
    with c3:
        st.write("")
        st.write("")
        quiz_uret_btn = st.button("🎯 Yeni Quiz Üret", use_container_width=True, type="primary")

    if quiz_uret_btn:
        try:
            with st.spinner("Ders notundan sorular hazırlanıyor..."):
                st.session_state.quiz_sorulari = quiz_olustur(
                    api_key, st.session_state.ders_metni, soru_sayisi, zorluk
                )
                st.session_state.quiz_degerlendirildi = False
                st.rerun()
        except Exception as e:
            st.error(f"Quiz üretilirken hata oluştu: {e}")

    if st.session_state.quiz_sorulari:
        with st.form("quiz_formu"):
            for idx, q in enumerate(st.session_state.quiz_sorulari):
                st.markdown(f"**Soru {idx + 1}:** {q['soru']}")
                st.radio(
                    f"Soru {idx + 1} cevabınız:",
                    q["secenekler"],
                    index=None,
                    key=f"soru_{idx}",
                    label_visibility="collapsed",
                )
                st.divider()

            bitir_btn = st.form_submit_button("✅ Testi Bitir ve Puanla", type="primary")
            if bitir_btn:
                st.session_state.quiz_degerlendirildi = True

        if st.session_state.quiz_degerlendirildi:
            dogru_sayisi = 0
            toplam = len(st.session_state.quiz_sorulari)
            for idx, q in enumerate(st.session_state.quiz_sorulari):
                secilen = st.session_state.get(f"soru_{idx}")
                dogru = q["dogru_cevap"]
                if secilen == dogru:
                    dogru_sayisi += 1
                    st.success(f"**Soru {idx + 1}: Doğru!** — {q['aciklama']}")
                else:
                    st.error(
                        f"**Soru {idx + 1}: Yanlış.** Senin cevabın: *{secilen or 'Boş'}* | "
                        f"Doğru cevap: **{dogru}**\n\nAçıklama: {q['aciklama']}"
                    )
            puan = round((dogru_sayisi / toplam) * 100)
            st.metric(label="Final Skorun", value=f"{puan} / 100", delta=f"{dogru_sayisi} / {toplam} Doğru")

with sekme_soru:
    st.subheader("Sadece Ders Notuna Bağlı Asistan")
    st.caption("Model düşük sıcaklık (temperature=0.1) ile çalışır; notta olmayan sorulara uydurma cevap vermez.")

    for mesaj in st.session_state.sohbet_gecmisi:
        with st.chat_message(mesaj["rol"]):
            st.markdown(mesaj["icerik"])

    soru = st.chat_input("Ders notuyla ilgili bir soru yaz...")
    if soru:
        st.session_state.sohbet_gecmisi.append({"rol": "user", "icerik": soru})
        with st.chat_message("user"):
            st.markdown(soru)

        with st.chat_message("assistant"):
            try:
                with st.spinner("Not taranıyor..."):
                    cevap = asistana_sor(api_key, st.session_state.ders_metni, soru)
                st.markdown(cevap)
                st.session_state.sohbet_gecmisi.append({"rol": "assistant", "icerik": cevap})
            except Exception as e:
                st.error(f"Cevap alınırken hata oluştu: {e}")
