import json
import re
import time
from google import genai
from google.genai import types

# Öncelik sırasına göre denenecek modeller (biri yoğunsa otomatik diğerine geçer)
MODELLER = [
    "gemini-3.5-flash-lite",
    "gemini-2.0-flash",
    "gemini-2.0-flash-lite",
    "gemini-1.5-flash",
]


def _istemci_olustur(api_key: str):
    if not api_key or not api_key.strip():
        raise ValueError("Lütfen geçerli bir Gemini API anahtarı girin.")
    return genai.Client(api_key=api_key.strip())


def _guvenli_istek_gonder(client, contents: str, config):
    son_hata = None
    for model_adi in MODELLER:
        for deneme in range(2):
            try:
                return client.models.generate_content(
                    model=model_adi,
                    contents=contents,
                    config=config,
                )
            except Exception as e:
                son_hata = e
                hata_metni = str(e)
                # 503 (yoğunluk) veya 429 (hız sınırı) ise kısa bekleyip tekrar dene
                if "503" in hata_metni or "UNAVAILABLE" in hata_metni or "429" in hata_metni:
                    time.sleep(2)
                    continue
                # Model bulunamadıysa (404) bir sonraki modele geç
                if "404" in hata_metni or "NOT_FOUND" in hata_metni:
                    break
                raise e
    raise son_hata


def ders_ozeti_cikar(api_key: str, ders_metni: str, detay_seviyesi: str = "Detaylı Sınav Özeti") -> str:
    client = _istemci_olustur(api_key)

    if detay_seviyesi == "Kısa Özet":
        talimat = (
            "Sen uzman bir üniversite eğitim asistanısın. Sana verilen ders notunu "
            "sadece ana fikri ve en kritik maddeleri kapsayacak şekilde KISA, net ve "
            "akılda kalıcı madde işaretleriyle Türkçe olarak özetle."
        )
    else:
        talimat = (
            "Sen uzman bir üniversite eğitim asistanısın. Sana verilen ders notunu "
            "öğrencinin sınava hazırlanabileceği şekilde şu 3 başlık altında Türkçe özetle:\n"
            "1. **Ana Konu Başlıkları**\n"
            "2. **Önemli Kavramlar ve Tanımlar**\n"
            "3. **Sınavda Çıkabilecek Kritik Noktalar**\n"
            "Sadece verilen ders notundaki bilgilere dayan, dışarıdan bilgi ekleme."
        )

    response = _guvenli_istek_gonder(
        client,
        contents=f"Aşağıdaki ders notunu özetle:\n\n{ders_metni[:25000]}",
        config=types.GenerateContentConfig(
            system_instruction=talimat,
            temperature=0.3,
        ),
    )
    return response.text


def quiz_olustur(api_key: str, ders_metni: str, soru_sayisi: int = 5, zorluk: str = "Orta") -> list:
    client = _istemci_olustur(api_key)

    sistem_talimati = (
        "Sen bir üniversite sınav hazırlama asistanısın. Verilen ders notuna dayanarak "
        "çoktan seçmeli Türkçe sorular üret. "
        "Çıktın SADECE geçerli bir JSON dizisi (list) olmalıdır. "
        "Markdown kod bloğu veya ekstra açıklama yazma. "
        "Her soru nesnesi tam olarak şu anahtarlara sahip olmalıdır:\n"
        '- "soru": Soru metni\n'
        '- "secenekler": ["A) ...", "B) ...", "C) ...", "D) ..."]\n'
        '- "dogru_cevap": Doğru seçeneğin tam metni (secenekler listesindekiyle birebir aynı)\n'
        '- "aciklama": Doğru cevabın kısa açıklaması'
    )

    istek = (
        f"Zorluk seviyesi: {zorluk}\n"
        f"Soru sayısı: {soru_sayisi}\n\n"
        f"Ders Notu:\n{ders_metni[:25000]}"
    )

    response = _guvenli_istek_gonder(
        client,
        contents=istek,
        config=types.GenerateContentConfig(
            system_instruction=sistem_talimati,
            temperature=0.4,
            response_mime_type="application/json",
        ),
    )

    ham_cikti = response.text.strip()
    ham_cikti = re.sub(r"^```json\s*|\s*```$", "", ham_cikti, flags=re.MULTILINE).strip()

    sorular = json.loads(ham_cikti)
    if not isinstance(sorular, list) or len(sorular) == 0:
        raise ValueError("Model geçerli bir soru listesi döndürmedi.")
    return sorular


def asistana_sor(api_key: str, ders_metni: str, kullanici_sorusu: str) -> str:
    client = _istemci_olustur(api_key)

    sistem_talimati = (
        "Sen sadece yüklenen ders notuna bağlı kalarak cevap veren bir çalışma asistanısın. "
        "KESİN KURAL: Kullanıcının sorusunun cevabı verilen ders notunda açıkça yer almıyorsa "
        "kendi bilgini ASLA kullanma ve tahmin yürütme. Sadece şu cevabı ver: "
        "'Bu bilgi yüklenen ders notunda yer almıyor.' "
        "Cevap notta varsa açık, anlaşılır ve Türkçe şekilde yanıtla."
    )

    istek = (
        f"DERS NOTU:\n{ders_metni[:25000]}\n\n"
        f"ÖĞRENCİ SORUSU: {kullanici_sorusu}"
    )

    response = _guvenli_istek_gonder(
        client,
        contents=istek,
        config=types.GenerateContentConfig(
            system_instruction=sistem_talimati,
            temperature=0.1,
        ),
    )
    return response.text
