import os
import requests
import fitz  # PyMuPDF for PDF text extraction
import streamlit as st
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# ✅ Groq API Setup
GROQ_API_KEY = os.getenv("GROQ_API_KEY")  # Set this in your environment
if not GROQ_API_KEY:
    st.error("❌ GROQ_API_KEY environment variable not set. Please set it before running the app.")
    st.stop()

GROQ_MODEL = "llama3-70b-8192"   # Verified working Groq model
GROQ_FALLBACK_MODELS = ["llama3-8b-8192", "mixtral-8x7b-32768"]  # Fallback models
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"

# ✅ Initialize WebDriver
def init_driver():
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    return webdriver.Chrome(options=options)

# ✅ Scrape latest conference call transcript PDF from Screener
def get_concall_pdf_link(company_symbol):
    driver = init_driver()
    url = f"https://www.screener.in/company/{company_symbol}/consolidated/"
    driver.get(url)

    wait = WebDriverWait(driver, 15)
    try:
        transcript_element = wait.until(EC.presence_of_element_located((
            By.XPATH,
            "//div[contains(@class, 'documents concalls')]//ul[@class='list-links']/li[1]/a[contains(text(), 'Transcript')]"
        )))
        pdf_link = transcript_element.get_attribute("href")
        driver.quit()
        return pdf_link
    except:
        driver.quit()
        return None

# ✅ Download the PDF
def download_pdf(pdf_url, company_symbol, doc_type="concall"):
    if not pdf_url:
        return None

    folder = "pdfs"
    os.makedirs(folder, exist_ok=True)
    pdf_path = os.path.join(folder, f"{company_symbol}_{doc_type}.pdf")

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

# ✅ Extract text from the downloaded PDF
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

# ✅ Chunk Text
def chunk_text(text, max_chars=4000):
    """Split text into chunks within safe limits for Groq"""
    if not text:
        return []
    
    chunks = []
    remaining_text = text
    
    while len(remaining_text) > max_chars:
        # Find a good split point (end of sentence)
        split_at = remaining_text.rfind(".", 0, max_chars)
        if split_at == -1:
            # If no period found, try space
            split_at = remaining_text.rfind(" ", 0, max_chars)
            if split_at == -1:
                split_at = max_chars
        
        chunk = remaining_text[:split_at+1].strip()
        if chunk:  # Only add non-empty chunks
            chunks.append(chunk)
        
        remaining_text = remaining_text[split_at+1:].strip()
    
    # Add remaining text as last chunk
    if remaining_text.strip():
        chunks.append(remaining_text.strip())
    
    print(f"📄 Split text into {len(chunks)} chunks")
    for i, chunk in enumerate(chunks):
        print(f"   Chunk {i+1}: {len(chunk)} characters")
    
    return chunks

# ✅ Generate Conference Call Analysis using Groq Llama 3 API
def analyze_text_with_groq(text, retries=5, backoff=5):
    # Clean and validate text input
    if not text or len(text.strip()) == 0:
        raise ValueError("Empty or invalid text provided")
    
    # Truncate text if it's too long (Groq has limits)
    max_text_length = 32000  # Conservative limit for Groq
    if len(text) > max_text_length:
        text = text[:max_text_length] + "... [truncated]"
        print(f"⚠️ Text truncated to {max_text_length} characters")
    
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": GROQ_MODEL,
        "messages": [
            {"role": "system", "content": "You are a financial analyst. Provide structured insights from conference call transcripts."},
            {"role": "user", "content": f"Summarize and give key business insights from this conference call transcript:\n\n{text}"}
        ],
        "max_tokens": 1000,
        "temperature": 0.2
    }

    for attempt in range(retries):
        try:
            print(f"🔹 Attempt {attempt + 1}: Sending request to Groq API...")
            print(f"🔹 Text length: {len(text)} characters")
            print(f"🔹 Model: {GROQ_MODEL}")
            
            resp = requests.post(GROQ_API_URL, json=payload, headers=headers, timeout=60)
            
            if resp.status_code == 400:
                # Bad Request - let's see what the API is saying
                error_detail = resp.json() if resp.headers.get('content-type', '').startswith('application/json') else resp.text
                print(f"❌ Bad Request (400): {error_detail}")
                
                # Try to fix common issues
                if "model" in str(error_detail).lower() or "not found" in str(error_detail).lower():
                    # Try fallback models
                    for fallback_model in GROQ_FALLBACK_MODELS:
                        print(f"🔄 Trying fallback model: {fallback_model}")
                        payload["model"] = fallback_model
                        try:
                            resp = requests.post(GROQ_API_URL, json=payload, headers=headers, timeout=60)
                            if resp.status_code == 200:
                                print(f"✅ Success with fallback model: {fallback_model}")
                                data = resp.json()
                                if "choices" in data and len(data["choices"]) > 0:
                                    return data["choices"][0]["message"]["content"].strip()
                        except:
                            continue
                    
                    # If all fallbacks fail, raise error
                    raise Exception(f"All models failed. Last error: {error_detail}")
                    
                elif "length" in str(error_detail).lower() or "token" in str(error_detail).lower():
                    # Text too long, truncate more aggressively
                    text = text[:16000] + "... [truncated]"
                    payload["messages"][1]["content"] = f"Summarize and give key business insights from this conference call transcript:\n\n{text}"
                    print(f"🔄 Truncating text to {len(text)} characters")
                    continue
                else:
                    raise Exception(f"Bad Request: {error_detail}")
                    
            elif resp.status_code == 429:  # rate limit
                wait = backoff * (attempt + 1)
                print(f"⚠️ Rate limit hit, waiting {wait}s before retry...")
                time.sleep(wait)
                continue
            elif resp.status_code == 401:
                raise Exception("❌ Unauthorized: Check your Groq API key")
            elif resp.status_code == 403:
                raise Exception("❌ Forbidden: API key may be invalid or expired")
            elif resp.status_code >= 500:
                print(f"⚠️ Server error {resp.status_code}, retrying...")
                time.sleep(backoff * (attempt + 1))
                continue
                
            resp.raise_for_status()
            data = resp.json()
            
            if "choices" not in data or len(data["choices"]) == 0:
                raise Exception("❌ Invalid response format from Groq API")
                
            return data["choices"][0]["message"]["content"].strip()
            
        except requests.exceptions.RequestException as e:
            if attempt == retries - 1:  # Last attempt
                raise Exception(f"❌ Request failed after {retries} attempts: {str(e)}")
            print(f"⚠️ Request attempt {attempt + 1} failed: {e}")
            time.sleep(backoff * (attempt + 1))
            continue
        except Exception as e:
            if attempt == retries - 1:  # Last attempt
                raise Exception(f"❌ Failed after {retries} attempts: {str(e)}")
            print(f"⚠️ Attempt {attempt + 1} failed: {e}")
            time.sleep(backoff * (attempt + 1))
            continue

    raise Exception("❌ Failed after multiple retries")

# ✅ Analyze Full PDF
def analyze_pdf_text(pdf_text):
    try:
        if not pdf_text or len(pdf_text.strip()) == 0:
            raise ValueError("No text content to analyze")
        
        print(f"📊 Total PDF text length: {len(pdf_text)} characters")
        
        chunks = chunk_text(pdf_text, max_chars=4000)
        
        if not chunks:
            raise ValueError("No text chunks created for analysis")
        
        all_summaries = []

        for i, chunk in enumerate(chunks, start=1):
            print(f"🔹 Analyzing chunk {i}/{len(chunks)} ({len(chunk)} chars)")
            try:
                summary = analyze_text_with_groq(chunk)
                if summary:
                    all_summaries.append(summary)
                else:
                    print(f"⚠️ Chunk {i} returned empty summary")
            except Exception as e:
                print(f"❌ Error analyzing chunk {i}: {e}")
                # Continue with other chunks instead of failing completely
                continue

        if not all_summaries:
            raise Exception("No summaries generated from any chunks")

        # Final synthesis
        print("🔄 Synthesizing final summary...")
        combined_text = "\n\n".join(all_summaries)
        
        if len(combined_text) > 8000:  # Limit for final synthesis
            combined_text = combined_text[:8000] + "... [truncated for synthesis]"
        
        final_summary = analyze_text_with_groq(
            f"Here are multiple summaries from a conference call transcript:\n\n{combined_text}\n\nProvide a single clear structured summary with key financial insights from the conference call transcript."
        )
        
        return final_summary
        
    except Exception as e:
        print(f"❌ Error in analyze_pdf_text: {e}")
        raise Exception(f"Failed to analyze PDF text: {str(e)}")

# ✅ Streamlit App
st.title("📊 Conference Call Transcript Analyzer (Groq)")

# Add some helpful information
st.markdown("""
This app analyzes conference call transcripts from Indian companies using Groq's Llama 3.1 API.
Enter a company symbol (e.g., TCS, RELIANCE, INFY) to get started.
""")

company_symbol = st.text_input("Enter Company Symbol (e.g., TCS, RELIANCE, NH):").upper()

if st.button("Analyze Conference Call"):
    if company_symbol:
        try:
            with st.spinner("🔍 Fetching latest Conference Call Transcript..."):
                pdf_url = get_concall_pdf_link(company_symbol)

            if pdf_url:
                st.success(f"✅ Found PDF: {pdf_url}")

                with st.spinner("📥 Downloading PDF..."):
                    pdf_path = download_pdf(pdf_url, company_symbol, doc_type="concall")

                if pdf_path:
                    st.success("✅ PDF downloaded successfully")

                    with st.spinner("📖 Extracting text..."):
                        pdf_text = extract_text_from_pdf(pdf_path)

                    if pdf_text:
                        st.info(f"📄 Extracted {len(pdf_text)} characters of text")
                        
                        with st.spinner("🤖 Analyzing with Llama 3.1 (Groq API)..."):
                            try:
                                insights = analyze_pdf_text(pdf_text)
                                
                                st.subheader("📊 Business Insights from Conference Call")
                                st.write(insights)
                                
                                # Add download option for insights
                                st.download_button(
                                    label="📥 Download Insights as Text",
                                    data=insights,
                                    file_name=f"{company_symbol}_concall_insights.txt",
                                    mime="text/plain"
                                )
                                
                            except Exception as e:
                                st.error(f"❌ Analysis failed: {str(e)}")
                                st.info("💡 Try with a different company or check if the PDF contains readable text")
                    else:
                        st.error("❌ No text could be extracted from the PDF")
                        st.info("💡 The PDF might be image-based or corrupted")
                else:
                    st.error("❌ Failed to download PDF")
                    st.info("💡 Check your internet connection or try again later")
            else:
                st.error("⚠️ No recent Conference Call Transcript found")
                st.info("💡 Try with a different company symbol or check if the company has recent conference calls")
        except Exception as e:
            st.error(f"❌ An unexpected error occurred: {str(e)}")
            st.info("💡 Check the console for detailed error information")
    else:
        st.warning("Please enter a valid company symbol")
