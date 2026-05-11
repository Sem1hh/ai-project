İnşaat Sektöründe Mevzuata Uygunluk Ajanı


 Özellikler
- RAG (Retrieval-Augmented Generation): Yerel PDF yönetmeliklerinden (İmar, Deprem vb.) veri çekerek halüsinasyonu minimize eder.
- Çok Adımlı Akıl Yürütme (Reasoning): Gelen sorunun tipine göre (mevzuat mı, hesaplama mı) doğru aracı seçer.
- Otonom Araç Kullanımı (Tool-Calling): Matematiksel hesaplamalar ve vektör tabanlı arama için özelleşmiş araçlar (Tools) kullanır.
- Şeffaf Kaynak Gösterimi:** Her yanıtın sonunda, bilginin hangi yönetmeliğin hangi sayfasından alındığını belirtir.

---
Kurulum Rehberi:

1. Gereksinimler:
Python: 3.10 veya üzeri sürüm yüklü olmalıdır.
Groq API Key: [Groq Cloud](https://console.groq.com) üzerinden ücretsiz bir API anahtarını alabilirsiniz.

2. Projeyi Hazırlama:
Projeyi bilgisayarınıza indirdikten sonra terminal üzerinden proje klasörüne gidin:
cd "proje-klasor-yolu"

3. Sanal Ortam (Virtual Environment) Oluşturma:
Bağımlılıkların izole edilmesi için bir sanal ortam oluşturulması önerilir:

python -m venv ajan_env

 Aktifleştirmek için (Windows):
.\ajan_env\Scripts\activate

4. Gerekli Kütüphanelerin Kurulması:
Aşağıdaki komutla tüm teknik altyapıyı tek seferde kurabilirsiniz:

pip install streamlit langchain langchain-groq langchain-community faiss-cpu sentence-transformers pypdf python-dotenv

5. API Anahtarı ve Klasör Yapılandırması:
Proje ana dizininde .env adında bir dosya oluşturun.

İçerisine API anahtarınızı ekleyin:

Kod snippet'i
GROQ_API_KEY=gsk_sizin_api_anahtariniz
yönetmelikler/ klasörünün içine analiz edilmesini istediğiniz PDF dökümanlarını yükleyin.

Kullanım:
Uygulamayı başlatmak için terminale şu komutu yazın:

streamlit run arayuz.py

Uygulama tarayıcınızda (genellikle localhost:8501) açılacaktır. Arayüz üzerinden:

Mevzuat Soruları: "Deprem yönetmeliğine göre kolon kiriş birleşim yerleri nasıl olmalı?"

Hesaplama Soruları: "50 m2'lik bir alan için, m2'ye 40 tuğla gidiyorsa toplam kaç tuğla gerekir?"

Karma Sorular: "Yönetmelikteki X maddesine göre hesaplama yap."


Klasör Yapısı:
arayuz.py: Ana uygulama kodu ve Streamlit arayüzü.

yönetmelikler/: Sistemin okuduğu ham PDF dökümanları.

santiye_hafizasi/: PDF'lerin vektörleştirilmiş verilerinin tutulduğu yerel veri tabanı (FAISS).

.env: API anahtarı gibi hassas bilgilerin tutulduğu gizli dosya.

README.md: Kurulum rehberi.