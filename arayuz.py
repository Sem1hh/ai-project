import streamlit as st
import os
import re
import warnings
from dotenv import load_dotenv

from langchain_groq import ChatGroq
from langchain_classic.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_community.document_loaders import PyPDFDirectoryLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_core.tools import create_retriever_tool, tool

# Ortam değişkenlerini (.env) yükle
load_dotenv()

# Gereksiz terminal uyarılarını kapat
warnings.filterwarnings("ignore")
os.environ["TRANSFORMERS_VERBOSITY"] = "error"
import logging
logging.getLogger("transformers").setLevel(logging.ERROR)

# SAYFA AYARLARI
st.set_page_config(page_title="İnşaat AI Asistanı", page_icon="🏗️", layout="wide")

#  ARAYÜZ
st.markdown("""
    <style>
    .main { background-color: #f8fafc; }
    .stButton>button {
        width: 100%;
        border-radius: 8px;
        background-color: #0f172a;
        color: white;
        border: none;
        padding: 10px;
        transition: 0.3s;
        font-weight: bold;
    }
    .stButton>button:hover { background-color: #fbbf24; color: #0f172a; }
    .sidebar .sidebar-content { background-color: #0f172a; color: white; }
    .chat-bubble {
        padding: 15px;
        border-radius: 15px;
        margin-bottom: 10px;
        border: 1px solid #e2e8f0;
    }
    h1 { color: #0f172a; font-family: 'Inter', sans-serif; font-weight: 800; }
    </style>
    """, unsafe_allow_html=True)

# SABİTLER
DB_KLASOR = "santiye_hafizasi"
KLASOR_YOLU = "yönetmelikler"

def bozuk_karakterleri_temizle(metin):
    """PDF'lerden gelen bozuk Unicode surrogat karakterleri temizler."""
    if not metin:
        return metin
    return re.sub(r'[\ud800-\udfff]', '', metin)

# 1. ARAÇ (TOOL): HESAPLAMA ARACI
@tool
def insaat_hesaplayici(matematiksel_ifade: str) -> str:
    """
    İnşaat alanında m2 hesabı, beton hacmi, tuğla sayısı veya maliyet tahmini gibi
    matematiksel işlemleri yapmak için kullanılır.
    Örnek girdi: '10 * 15', '(200 / 4) * 1.5'
    """
    try:
        sonuc = eval(matematiksel_ifade)
        return f"Hesaplama Başarılı. Sonuç: {sonuc}"
    except Exception as e:
        return "Hesaplama hatası: Lütfen sayıları ve matematiksel operatörleri (+, -, *, /) doğru kullanın."

# SİSTEM VE AJAN HAZIRLIĞI (CACHE İLE OPTİMİZE EDİLMİŞ)
@st.cache_resource
def sistemi_hazirla():
    embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
   
    # Veri tabanı varsa yükle, yoksa PDF'leri oku ve oluştur
    if os.path.exists(DB_KLASOR):
        vector_store = FAISS.load_local(DB_KLASOR, embeddings, allow_dangerous_deserialization=True)
    else:
        loader = PyPDFDirectoryLoader(KLASOR_YOLU)
        dokumanlar = loader.load()

        for dok in dokumanlar:
            dok.page_content = bozuk_karakterleri_temizle(dok.page_content)
            if "source" in dok.metadata:
                # Source bilgisini formatlıyoruz ki ajan belge adını kolay anlasın
                temiz_kaynak = bozuk_karakterleri_temizle(dok.metadata["source"])
                dok.metadata["source"] = os.path.basename(temiz_kaynak)

        text_splitter = RecursiveCharacterTextSplitter(chunk_size=700, chunk_overlap=100)
        parcalar = text_splitter.split_documents(dokumanlar)
        vector_store = FAISS.from_documents(parcalar, embeddings)
        vector_store.save_local(DB_KLASOR)
   
    # 2. ARAÇ (TOOL): MEVZUAT ARAMA (RAG)
    retriever = vector_store.as_retriever(search_kwargs={"k": 10})
    mevzuat_araci = create_retriever_tool(
        retriever, 
        "mevzuat_arama", 
        "İnşaat yönetmelikleri ve kanunlarında yasal teknik arama yapmak için kullanılır. Metin sorguları alır."
    )
    
    # Ajanın alet çantası
    tools = [mevzuat_araci, insaat_hesaplayici]
   
    # LLM Tanımlaması
    llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0)
    
    # GELİŞMİŞ PROMPT VE KARAR MEKANİZMASI
    system_prompt = """Sen inşaat mevzuatı ve şantiye yönetimi konusunda uzman, kıdemli bir şantiye şefisin.
    Kullanıcı sana sorular sorduğunda şu adımları izlemelisin:
    1. Yasal ve teknik sorular için 'mevzuat_arama', hesaplamalar için 'insaat_hesaplayici' aracını kullan.
    2. KRİTİK KURAL: Araçtan gelen metni okuduğunda soruya dair mantıklı bir cevap görüyorsan, BAŞKA HİÇBİR ARAMA YAPMADAN DERHAL KULLANICIYA YANIT VER (Final Answer).
    3. Mükemmel cevabı aramak için aynı aracı defalarca çalıştırma. Bulduğun ilk doğru bilgiyi derle ve sun.
    4. Yanıt verdiğinde cümlenin sonuna MUTLAKA belgenin kaynağını (Örn: [Kaynak: İmar_Yönetmeliği.pdf]) ekle.
    5. Bilgi bulamazsan uydurma, 'Yönetmelik kayıtlarında bu bilgiye ulaşamadım' de.
    6. Yanıtlarını profesyonel, anlaşılır ve maddeler halinde ver."""
    prompt = ChatPromptTemplate.from_messages([
        ("system", system_prompt),
        MessagesPlaceholder(variable_name="chat_history"),
        ("human", "{input}"),
        MessagesPlaceholder(variable_name="agent_scratchpad"),
    ])
   
    agent = create_tool_calling_agent(llm, tools, prompt)
    return AgentExecutor(
        agent=agent, 
        tools=tools, 
        verbose=True, 
        max_iterations=5, # Ajan en fazla 5 kere araç kullanmayı deneyebilir
        early_stopping_method="force" # Sınır dolarsa hata verme, elindeki veriyle cevap üret
    )
# ARAYÜZ YERLEŞİMİ
col1, col2 = st.columns([4, 1])
with col1:
    st.title("🏗️ Mevzuat Uygunluk Ajanı")
    st.caption("Mimar & Şantiye Şefleri İçin Akıllı Mevzuat ve Metraj Asistanı")

# YAN PANEL (SIDEBAR)
with st.sidebar:
    st.image("https://cdn-icons-png.flaticon.com/512/4322/4322991.png", width=100)
    st.header("Kontrol Paneli")
    st.info("🤖 Model: Llama-3.3-70B\n🔧 Aktif Araçlar: RAG, Hesap Makinesi\n📂 Veri: Yerel Yönetmelikler")
    
    if st.button("🗑️ Hafızayı (Vektör DB) Sıfırla"):
        if os.path.exists(DB_KLASOR):
            import shutil
            shutil.rmtree(DB_KLASOR)
            st.rerun()

# MESAJ GEÇMİŞİNİ BAŞLAT
if "messages" not in st.session_state:
    st.session_state.messages = []

# ESKİ MESAJLARI EKRANA BAS
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# KULLANICI GİRİŞİ VE AJAN YANITI
if prompt_input := st.chat_input("Mevzuat sorun veya bir metraj hesabı yaptırın..."):
    prompt_input = bozuk_karakterleri_temizle(prompt_input)
   
    st.session_state.messages.append({"role": "user", "content": prompt_input})
    with st.chat_message("user"):
        st.markdown(prompt_input)

    with st.chat_message("assistant"):
        with st.spinner("Ajan düşünüyor ve dokümanları analiz ediyor..."):
            executor = sistemi_hazirla()
            try:
                response = executor.invoke({"input": prompt_input, "chat_history": st.session_state.messages[:-1]})
                full_response = response["output"]
                
                # ZORUNLU DURUŞ MESAJINI YAKALAMA VE GÜZELLEŞTİRME
                if "Agent stopped due to max iterations" in full_response:
                    full_response = "Sistemdeki mevcut yönetmelik kayıtlarında sorduğunuz konuyla ilgili net bir bulguya rastlanamadı. Lütfen sorunuzu farklı terimlerle ifade etmeyi deneyin."
                
                st.markdown(full_response)
                st.session_state.messages.append({"role": "assistant", "content": full_response})
            except Exception as e:
                st.error(f"Sistem Hatası: {str(e)}")