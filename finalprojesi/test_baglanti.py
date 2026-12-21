from google import genai

client = genai.Client(api_key="BURAYA_GEMINI_API_ANAHTARINIZI_YAZIN")

response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents="Merhaba! Ben Ders Notu ve Quiz Asistanı projemi geliştiriyorum. Bağlantı başarılıysa bana kısaca başarılar dile."
)

print("Yapay Zeka Cevabı:", response.text)