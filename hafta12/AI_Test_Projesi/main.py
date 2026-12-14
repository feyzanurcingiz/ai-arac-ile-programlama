import ast
from datetime import datetime
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

HEDEF_DOSYA_VARSAYILAN = "hedef.py"
TEST_DOSYASI = "test_uretilen.py"
RAPOR_DOSYASI = "rapor.txt"


def baslik_yaz(hedef_dosya=HEDEF_DOSYA_VARSAYILAN):
    print("\n" + "=" * 62)
    print("  YAPAY ZEKÂ DESTEKLİ OTOMATİK BİRİM TEST VE HATA ANALİZ SİSTEMİ")
    print(f"  Aktif Hedef Dosya: {hedef_dosya}")
    print("=" * 62)
    print("1 - Kaynak kodu göster")
    print("2 - Kaynak kodu sözdizimi kontrolü yap")
    print("3 - Yapay zekâ ile test üret")
    print("4 - Üretilen testleri göster")
    print("5 - Testleri çalıştır")
    print("6 - Test sonuçlarını analiz et")
    print("7 - Yapay zekâ ile hata analizi yap")
    print("8 - Rapor oluştur / göster")
    print("9 - Tüm işlemleri sırayla otomatik çalıştır")
    print("0 - Çıkış")
    print("-" * 62)


def kaynak_kodu_oku(dosya_adi=HEDEF_DOSYA_VARSAYILAN):
    if not os.path.exists(dosya_adi):
        print(f"[HATA] '{dosya_adi}' bulunamadı.")
        return None
    try:
        with open(dosya_adi, "r", encoding="utf-8") as f:
            icerik = f.read()
        if not icerik.strip():
            print(f"[UYARI] '{dosya_adi}' dosyası boş.")
            return None
        print(f"[OK] '{dosya_adi}' okundu.")
        return icerik
    except Exception as e:
        print(f"[HATA] Dosya okunurken sorun oluştu: {e}")
        return None


def kod_kontrol(kaynak_kod, dosya_adi=HEDEF_DOSYA_VARSAYILAN):
    if not kaynak_kod:
        print("[UYARI] Önce kaynak kod okunmalıdır.")
        return False
    try:
        ast.parse(kaynak_kod, filename=dosya_adi)
        print(f"[OK] '{dosya_adi}' sözdizimi hatasız.")
        return True
    except SyntaxError as e:
        print(f"[HATA] Sözdizimi hatası (Satır {e.lineno}): {e.msg}")
        return False


def _ai_istek_gonder(sistem_mesaji, kullanici_mesaji):
    openai_key = os.environ.get("OPENAI_API_KEY", "").strip()
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()

    if not openai_key and not gemini_key:
        print("[HATA] Ortam değişkeninde OPENAI_API_KEY veya GEMINI_API_KEY bulunamadı.")
        return None

    try:
        if openai_key:
            print("[AI] OpenAI API üzerinden istek gönderiliyor...")
            payload = {
                "model": "gpt-4o-mini",
                "temperature": 0.2,
                "messages": [
                    {"role": "system", "content": sistem_mesaji},
                    {"role": "user", "content": kullanici_mesaji},
                ],
            }
            req = urllib.request.Request(
                "https://api.openai.com/v1/chat/completions",
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {openai_key}",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=45) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            return data["choices"][0]["message"]["content"]

        print("[AI] Gemini API üzerinden istek gönderiliyor...")
        payload = {
            "system_instruction": {"parts": [{"text": sistem_mesaji}]},
            "contents": [{"parts": [{"text": kullanici_mesaji}]}],
            "generationConfig": {"temperature": 0.2},
        }
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"gemini-3.5-flash-lite:generateContent?key={gemini_key}"
        )
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=45) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data["candidates"][0]["content"]["parts"][0]["text"]

    except urllib.error.HTTPError as e:
        print(f"[HATA] API HTTP hatası ({e.code}): {e.reason}")
        return None
    except Exception as e:
        print(f"[HATA] Yapay zekâ isteği başarısız oldu: {e}")
        return None


def _kod_temizle(metin):
    if not metin:
        return ""
    temiz = metin.strip()
    if temiz.startswith("```"):
        satirlar = temiz.splitlines()
        if satirlar and satirlar[0].startswith("```"):
            satirlar = satirlar[1:]
        if satirlar and satirlar[-1].strip() == "```":
            satirlar = satirlar[:-1]
        temiz = "\n".join(satirlar).strip()
    return temiz


def test_kodu_uret(kaynak_kod, modul_adi="hedef"):
    if not kaynak_kod:
        print("[UYARI] Test üretmek için önce kaynak kod okunmalıdır.")
        return None
    if not kod_kontrol(kaynak_kod, f"{modul_adi}.py"):
        print("[HATA] Sözdizimi hatalı kaynak kod yapay zekâya gönderilmedi.")
        return None

    sistem_mesaji = (
        "Sen kıdemli bir QA otomasyon mühendisisin. Yalnızca doğrudan çalıştırılabilir "
        "Python unittest kodu üret. Markdown, açıklama veya yorum bloğu ekleme. "
        "En az 8 anlamlı test metodu yaz ve normal durum, sınır değer (%0, %100, eşik), "
        "hatalı girdi, geçersiz indirim oranı, ondalıklı değer, ValueError istisna testi, "
        "kargo kuralı ve büyük değer testlerini kapsa."
    )
    kullanici_mesaji = (
        f"Aşağıdaki '{modul_adi}.py' dosyası için eksiksiz bir unittest dosyası üret. "
        f"Modülü 'from {modul_adi} import siparis_tutari_hesapla' şeklinde içe aktar:\n\n"
        f"{kaynak_kod}"
    )

    ham_yanit = _ai_istek_gonder(sistem_mesaji, kullanici_mesaji)
    test_kodu = _kod_temizle(ham_yanit)

    if not test_kodu:
        print("[HATA] Yapay zekâdan geçerli test kodu alınamadı.")
        return None

    try:
        ast.parse(test_kodu, filename=TEST_DOSYASI)
    except SyntaxError as e:
        print(f"[UYARI] Üretilen test kodunda sözdizimi hatası (Satır {e.lineno}), düzeltme isteniyor...")
        duzelt_mesaji = (
            f"Şu unittest kodunda sözdizimi hatası var (Satır {e.lineno}: {e.msg}). "
            f"Sadece hatasız çalıştırılabilir Python kodu döndür:\n\n{test_kodu}"
        )
        ikinci_yanit = _ai_istek_gonder(sistem_mesaji, duzelt_mesaji)
        test_kodu = _kod_temizle(ikinci_yanit)
        try:
            ast.parse(test_kodu, filename=TEST_DOSYASI)
        except SyntaxError as e2:
            print(f"[HATA] Düzeltme sonrası da sözdizimi hatası devam ediyor (Satır {e2.lineno}).")
            return None

    print("[OK] Birim test kodu üretildi.")
    return test_kodu


def test_dosyasini_kaydet(test_kodu):
    if not test_kodu or not test_kodu.strip():
        print("[HATA] Kaydedilecek test kodu boş olamaz.")
        return False
    try:
        with open(TEST_DOSYASI, "w", encoding="utf-8") as f:
            f.write(test_kodu.strip() + "\n")
        print(f"[OK] '{TEST_DOSYASI}' kaydedildi.")
        return True
    except Exception as e:
        print(f"[HATA] Test dosyası kaydedilemedi: {e}")
        return False


def testleri_calistir():
    if not os.path.exists(TEST_DOSYASI):
        print(f"[UYARI] Önce '{TEST_DOSYASI}' dosyası üretilmelidir.")
        return None
    print("[OK] Testler çalıştırılıyor...")
    try:
        sonuc = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", ".", "-p", TEST_DOSYASI, "-v"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
        )
        return {
            "returncode": sonuc.returncode,
            "stdout": sonuc.stdout,
            "stderr": sonuc.stderr,
        }
    except Exception as e:
        print(f"[HATA] Testler çalıştırılırken hata oluştu: {e}")
        return None


def test_sonucu_analiz_et(sonuc_sozlugu):
    if not sonuc_sozlugu:
        print("[UYARI] Analiz edilecek test sonucu bulunamadı.")
        return None

    birlesik = (sonuc_sozlugu.get("stdout", "") + "\n" + sonuc_sozlugu.get("stderr", "")).strip()
    basarili = sonuc_sozlugu.get("returncode", 1) == 0

    toplam_test = 0
    basarisiz_sayisi = 0
    hata_sayisi = 0

    for satir in birlesik.splitlines():
        s = satir.strip()
        if s.startswith("Ran ") and " test" in s:
            parcalar = s.split()
            if len(parcalar) >= 2 and parcalar[1].isdigit():
                toplam_test = int(parcalar[1])
        if s.startswith("FAILED ("):
            ic = s[len("FAILED (") : -1] if s.endswith(")") else s
            for parca in ic.split(","):
                parca = parca.strip()
                if parca.startswith("failures="):
                    val = parca.split("=", 1)[1].strip()
                    if val.isdigit():
                        basarisiz_sayisi = int(val)
                elif parca.startswith("errors="):
                    val = parca.split("=", 1)[1].strip()
                    if val.isdigit():
                        hata_sayisi = int(val)

    sorunlu = basarisiz_sayisi + hata_sayisi
    if toplam_test > 0:
        gecen = max(toplam_test - sorunlu, 0)
        ozet = f"{toplam_test} testin {gecen}'i geçti, {sorunlu} test başarısız/hatalı."
    else:
        ozet = "Testler başarıyla geçti." if basarili else "Testlerde başarısızlık veya hata tespit edildi."

    if basarili:
        print(f"[OK] Tüm testler başarılı. {ozet}")
    else:
        print(f"[UYARI] {ozet} (Başarısız: {basarisiz_sayisi}, Hata: {hata_sayisi})")

    return {
        "basarili": basarili,
        "toplam": toplam_test,
        "basarisiz": basarisiz_sayisi,
        "hata": hata_sayisi,
        "ozet": ozet,
        "cikti": birlesik,
    }


def hata_analizi(kaynak_kod, analiz_sonucu):
    if not analiz_sonucu:
        print("[UYARI] Hata analizi için önce testleri çalıştırıp analiz etmelisiniz.")
        return "Hata analizi yapılmadı."

    if analiz_sonucu["basarili"]:
        print("[OK] Testler başarılı olduğu için ek hata analizi gerekmedi.")
        return "Tüm testler başarılı; kaynak kod ve testler uyumlu."

    sistem_mesaji = (
        "Sen bir QA ve Python hata ayıklama uzmanısın. Başarısız unittest çıktısını ve "
        "kaynak kodu inceleyip kısa, net ve maddeler halinde şu soruyu yanıtla: "
        "'Hata kaynak kodda mı, testte mi?' Nedeni ve çözüm önerisini açıkça yaz."
    )
    kullanici_mesaji = (
        f"Test Özeti: {analiz_sonucu['ozet']}\n\n"
        f"Test Çıktısı:\n{analiz_sonucu['cikti']}\n\n"
        f"Kaynak Kod:\n{kaynak_kod}"
    )

    yanit = _ai_istek_gonder(sistem_mesaji, kullanici_mesaji)
    if yanit:
        print("[AI] Hata analizi tamamlandı.")
        return yanit.strip()

    print("[UYARI] Yapay zekâ hata analizi alınamadı; yerel özet kaydediliyor.")
    return f"Yerel Analiz: {analiz_sonucu['ozet']}\nDetay:\n{analiz_sonucu['cikti']}"


def rapor_olustur(hedef_dosya, analiz_sonucu, ai_analiz_metni, goster=False):
    zaman = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ozet_satiri = analiz_sonucu["ozet"] if analiz_sonucu else "Test sonucu yok."
    durum_satiri = "BAŞARILI" if (analiz_sonucu and analiz_sonucu["basarili"]) else "BAŞARISIZ / KONTROL GEREKLİ"

    bolum = (
        "\n" + "=" * 60 + "\n"
        f"Tarih / Saat : {zaman}\n"
        f"Hedef Dosya  : {hedef_dosya}\n"
        f"Genel Durum  : {durum_satiri}\n"
        f"Test Özeti   : {ozet_satiri}\n"
        "-" * 60 + "\n"
        "Yapay Zekâ Analizi:\n"
        f"{ai_analiz_metni}\n"
        + "=" * 60 + "\n"
    )

    try:
        with open(RAPOR_DOSYASI, "a", encoding="utf-8") as f:
            f.write(bolum)
        print(f"[OK] Rapor '{RAPOR_DOSYASI}' dosyasına eklendi.")
    except Exception as e:
        print(f"[HATA] Rapor yazılamadı: {e}")
        return

    if goster:
        try:
            with open(RAPOR_DOSYASI, "r", encoding="utf-8") as f:
                print("\n--- RAPOR.TXT İÇERİĞİ ---")
                print(f.read())
        except Exception as e:
            print(f"[HATA] Rapor okunamadı: {e}")


def tum_islemleri_otomatik_calistir(hedef_dosya):
    print("[AŞAMA 1] Kaynak kod okunuyor...")
    kod = kaynak_kodu_oku(hedef_dosya)
    if not kod:
        return None, None, None

    print("[AŞAMA 2] Python sözdizimi kontrol ediliyor...")
    if not kod_kontrol(kod, hedef_dosya):
        return kod, None, None

    print("[AŞAMA 3] Yapay zekâ testleri üretiyor...")
    modul_adi = os.path.splitext(os.path.basename(hedef_dosya))[0]
    test_kodu = test_kodu_uret(kod, modul_adi)
    if not test_kodu:
        print("[HATA] Test kodu üretilemediği için sonraki adımlar durduruldu.")
        return kod, None, None

    print("[AŞAMA 4] Test dosyası kaydediliyor...")
    if not test_dosyasini_kaydet(test_kodu):
        print("[HATA] Test dosyası kaydedilemediği için sonraki adımlar durduruldu.")
        return kod, None, None

    print("[AŞAMA 5] Testler çalıştırılıyor...")
    calisma_sonucu = testleri_calistir()
    analiz = test_sonucu_analiz_et(calisma_sonucu)

    print("[AŞAMA 6] Hata / sonuç analizi yapılıyor...")
    ai_analiz = hata_analizi(kod, analiz)

    print("[AŞAMA 7] Rapor oluşturuluyor...")
    rapor_olustur(hedef_dosya, analiz, ai_analiz, goster=False)
    print("[OK] Otomatik süreç tamamlandı.")
    return kod, analiz, ai_analiz


def menu():
    hedef_dosya = HEDEF_DOSYA_VARSAYILAN
    kaynak_kod = None
    son_test_sonucu = None
    son_analiz = None
    son_ai_analiz = None

    while True:
        baslik_yaz(hedef_dosya)
        secim = input("Seçiminiz (0-9): ").strip()

        if secim == "0":
            print("[OK] Programdan çıkılıyor.")
            break
        elif secim == "1":
            kaynak_kod = kaynak_kodu_oku(hedef_dosya)
            if kaynak_kod:
                print("\n--- KAYNAK KOD ---")
                print(kaynak_kod)
        elif secim == "2":
            if kaynak_kod is None:
                kaynak_kod = kaynak_kodu_oku(hedef_dosya)
            kod_kontrol(kaynak_kod, hedef_dosya)
        elif secim == "3":
            if kaynak_kod is None:
                kaynak_kod = kaynak_kodu_oku(hedef_dosya)
            modul_adi = os.path.splitext(os.path.basename(hedef_dosya))[0]
            uret = test_kodu_uret(kaynak_kod, modul_adi)
            if uret:
                test_dosyasini_kaydet(uret)
        elif secim == "4":
            if not os.path.exists(TEST_DOSYASI):
                print(f"[UYARI] '{TEST_DOSYASI}' henüz oluşturulmamış.")
            else:
                with open(TEST_DOSYASI, "r", encoding="utf-8") as f:
                    print(f"\n--- {TEST_DOSYASI} ---")
                    print(f.read())
        elif secim == "5":
            son_test_sonucu = testleri_calistir()
        elif secim == "6":
            son_analiz = test_sonucu_analiz_et(son_test_sonucu)
        elif secim == "7":
            if kaynak_kod is None:
                kaynak_kod = kaynak_kodu_oku(hedef_dosya)
            son_ai_analiz = hata_analizi(kaynak_kod, son_analiz)
            if son_ai_analiz:
                print("\n--- AI HATA ANALİZİ ---")
                print(son_ai_analiz)
        elif secim == "8":
            if son_analiz is None and son_ai_analiz is None:
                if os.path.exists(RAPOR_DOSYASI):
                    with open(RAPOR_DOSYASI, "r", encoding="utf-8") as f:
                        print(f"\n--- {RAPOR_DOSYASI} ---")
                        print(f.read())
                else:
                    print("[UYARI] Henüz rapor oluşturulmamış. Önce testleri çalıştırın veya 9'u seçin.")
            else:
                rapor_olustur(hedef_dosya, son_analiz, son_ai_analiz or "", goster=True)
        elif secim == "9":
            kaynak_kod, son_analiz, son_ai_analiz = tum_islemleri_otomatik_calistir(hedef_dosya)
        else:
            print("[UYARI] Geçersiz seçim. Lütfen 0 ile 9 arasında bir sayı girin.")


def main():
    menu()


if __name__ == "__main__":
    main()