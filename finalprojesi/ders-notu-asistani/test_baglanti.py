from google import genai

client = genai.Client(api_key="AQ.Ab8RN6LDi55JWIpBJXi6xxBkH7Wv3TJkPOxo0k_MozY67qwZDA")

response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents="Merhaba! Ben Ders Notu ve Quiz Asistanı projemi geliştiriyorum. Bağlantı başarılıysa bana kısaca başarılar dile."
)

print("Yapay Zeka Cevabı:", response.text)