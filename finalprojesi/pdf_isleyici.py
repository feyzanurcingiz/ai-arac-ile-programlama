import re
from pypdf import PdfReader

def pdf_oku_ve_temizle(dosya_yolu):
    okuyucu = PdfReader(dosya_yolu)
    ham_metin = ""
    
    for sayfa in okuyucu.pages:
        yazi = sayfa.extract_text()
        if yazi:
            ham_metin += yazi + "\n"
            
    temiz_metin = re.sub(r'\s+', ' ', ham_metin).strip()
    return temiz_metin, len(okuyucu.pages)

if __name__ == "__main__":
    metin, sayfa_sayisi = pdf_oku_ve_temizle("ML_Hafta1_Sunum.pdf")
    print(f"Başarılı! Toplam {sayfa_sayisi} sayfa okundu.")
    print(f"Toplam karakter sayısı: {len(metin)}")
    print("İlk 250 karakter:", metin[:250])