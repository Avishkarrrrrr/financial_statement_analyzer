import os
import requests
import fitz  # PyMuPDF
import streamlit as st
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# ================== Groq API Setup ==================
GROQ_API_KEY = os.getenv("GROQ_API_KEY")  # Set this in your environment
if not GROQ_API_KEY:
    st.error("❌ GROQ_API_KEY environment variable not set. Please set it before running the app.")
    st.stop()

GROQ_MODEL = "llama3-70b-8192"   # Verified working Groq model
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"

# ================== Init Selenium ==================
def init_driver():
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    return webdriver.Chrome(options=options)

# ================== Scrape PDF link ==================
def get_pdf_link(company_symbol):
    driver = init_driver()
    url = f"https://www.screener.in/company/{company_symbol}/consolidated/"
    driver.get(url)

    wait = WebDriverWait(driver, 15)
    try:
        first_row = wait.until(EC.presence_of_element_located(
            (By.XPATH, "//div[contains(@class, 'documents concalls')]//ul[@class='list-links']/li[1]")))

        try:
            ppt_element = first_row.find_element(By.XPATH, ".//a")
            pdf_link = ppt_element.get_attribute("href")
            driver.quit()
            return pdf_link
        except:
            driver.quit()
            return None
    except:
        driver.quit()
        return None

# ================== Download PDF ==================
def download_pdf(pdf_url, company_symbol):
    if not pdf_url:
        return None

    folder = "pdfs"
    os.makedirs(folder, exist_ok=True)
    pdf_path = os.path.join(folder, f"{company_symbol}.pdf")

    headers = {"User-Agent": "Mozilla/5.0"}

    try:
        response = requests.get(pdf_url, headers=headers, stream=True)
        response.raise_for_status()
        with open(pdf_path, "wb") as file:
            for chunk in response.iter_content(chunk_size=8192):
                file.write(chunk)
        return pdf_path
    except:
        return None

# ================== Extract Text ==================
def extract_text_from_pdf(pdf_path):
    text = ""
    with fitz.open(pdf_path) as doc:
        for page in doc:
            page_text = page.get_text("text")
            cleaned = "\n".join(
                [line.strip() for line in page_text.split("\n") if line.strip()]
            )
            text += cleaned + "\n"
    return text.strip()

# ================== Chunk Text ==================
def chunk_text(text, max_chars=6000):
    """Split text into chunks within safe limits for Groq"""
    chunks = []
    while len(text) > max_chars:
        split_at = text.rfind(".", 0, max_chars)
        if split_at == -1:
            split_at = max_chars
        chunks.append(text[:split_at+1])
        text = text[split_at+1:]
    if text:
        chunks.append(text)
    return chunks

# ================== Call Groq API ==================
def analyze_text_with_groq(text, retries=5, backoff=5):
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": GROQ_MODEL,
        "messages": [
            {"role": "system", "content": "You are a financial analyst. Provide structured business insights."},
            {"role": "user", "content": f"Summarize and give key business insights from this transcript:\n\n{text}"}
        ],
        "max_tokens": 1000,
        "temperature": 0.2
    }

    for attempt in range(retries):
        resp = requests.post(GROQ_API_URL, json=payload, headers=headers)
        if resp.status_code == 429:  # rate limit
            wait = backoff * (attempt + 1)
            print(f"⚠️ Rate limit hit, waiting {wait}s before retry...")
            time.sleep(wait)
            continue
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"].strip()

    raise Exception("❌ Failed after multiple retries due to rate limits")

# ================== Analyze Full PDF ==================
def analyze_pdf_text(pdf_text):
    chunks = chunk_text(pdf_text, max_chars=6000)
    all_summaries = []

    for i, chunk in enumerate(chunks, start=1):
        print(f"🔹 Analyzing chunk {i}/{len(chunks)}")
        summary = analyze_text_with_groq(chunk)
        all_summaries.append(summary)

    # Final synthesis
    combined_text = "\n\n".join(all_summaries)
    final_summary = analyze_text_with_groq(
        f"Here are multiple summaries:\n\n{combined_text}\n\nProvide a single clear structured summary with key financial insights."
    )
    return final_summary

# ================== Streamlit App ==================
st.title("📊 Company Concall / Investor Presentation Analyzer (Groq)")

company_symbol = st.text_input("Enter Company Symbol (e.g., TCS, RELIANCE, NH):").upper()

if st.button("Analyze"):
    if company_symbol:
        with st.spinner("🔍 Fetching latest Investor Presentation..."):
            pdf_url = get_pdf_link(company_symbol)

        if pdf_url:
            st.success(f"✅ Found PDF: {pdf_url}")

            with st.spinner("📥 Downloading PDF..."):
                pdf_path = download_pdf(pdf_url, company_symbol)

            if pdf_path:
                st.success("✅ PDF downloaded successfully")

                with st.spinner("📖 Extracting text..."):
                    pdf_text = extract_text_from_pdf(pdf_path)

                if pdf_text:
                    with st.spinner("🤖 Analyzing with Llama 3.1 (Groq API)..."):
                        insights = analyze_pdf_text(pdf_text)

                    st.subheader("📊 Business Insights")
                    st.write(insights)
                else:
                    st.error("❌ No text could be extracted from the PDF")
            else:
                st.error("❌ Failed to download PDF")
        else:
            st.error("⚠️ No recent Investor Presentation found")
    else:
        st.warning("Please enter a valid company symbol")
