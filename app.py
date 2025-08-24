from flask import Flask, render_template, request, jsonify, session
import os
import requests
import fitz  # PyMuPDF for PDF text extraction
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
from dotenv import load_dotenv
import json
import logging
from datetime import datetime

# Load environment variables from .env file
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.secret_key = os.urandom(24)

# ✅ Groq API Setup
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
if not GROQ_API_KEY:
    logger.error("❌ GROQ_API_KEY environment variable not set. Please set it before running the app.")
    print("❌ GROQ_API_KEY environment variable not set. Please set it before running the app.")
    exit(1)

GROQ_MODEL = "llama3-70b-8192"
GROQ_FALLBACK_MODELS = ["llama3-8b-8192", "mixtral-8x7b-32768"]
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"

logger.info(f"✅ Groq API configured with model: {GROQ_MODEL}")
logger.info(f"✅ Fallback models: {GROQ_FALLBACK_MODELS}")

# ✅ Initialize WebDriver
def init_driver():
    logger.info("🔧 Initializing Chrome WebDriver...")
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    driver = webdriver.Chrome(options=options)
    logger.info("✅ Chrome WebDriver initialized successfully")
    return driver

# ✅ Scrape latest conference call transcript PDF from Screener
def get_concall_pdf_link(company_symbol):
    logger.info(f"🔍 Searching for conference call transcript for company: {company_symbol}")
    driver = init_driver()
    url = f"https://www.screener.in/company/{company_symbol}/consolidated/"
    logger.info(f"🌐 Navigating to: {url}")
    
    driver.get(url)
    logger.info("⏳ Waiting for page to load...")

    wait = WebDriverWait(driver, 15)
    try:
        logger.info("🔍 Looking for transcript element...")
        transcript_element = wait.until(EC.presence_of_element_located((
            By.XPATH,
            "//div[contains(@class, 'documents concalls')]//ul[@class='list-links']/li[1]/a[contains(text(), 'Transcript')]"
        )))
        pdf_link = transcript_element.get_attribute("href")
        logger.info(f"✅ Found conference call transcript: {pdf_link}")
        driver.quit()
        return pdf_link
    except Exception as e:
        logger.error(f"❌ Failed to find conference call transcript: {str(e)}")
        driver.quit()
        return None

# ✅ Scrape latest Investor Presentation PDF from Screener
def get_presentation_pdf_link(company_symbol):
    logger.info(f"🔍 Searching for investor presentation for company: {company_symbol}")
    driver = init_driver()
    url = f"https://www.screener.in/company/{company_symbol}/consolidated/"
    logger.info(f"🌐 Navigating to: {url}")
    
    driver.get(url)
    logger.info("⏳ Waiting for page to load...")

    wait = WebDriverWait(driver, 15)
    try:
        logger.info("🔍 Looking for presentation element...")
        first_row = wait.until(EC.presence_of_element_located(
            (By.XPATH, "//div[contains(@class, 'documents concalls')]//ul[@class='list-links']/li[1]")))

        try:
            ppt_element = first_row.find_element(By.XPATH, ".//a[contains(text(), 'PPT')]")
            pdf_link = ppt_element.get_attribute("href")
            logger.info(f"✅ Found investor presentation: {pdf_link}")
            driver.quit()
            return pdf_link
        except Exception as e:
            logger.error(f"❌ Failed to find PPT element: {str(e)}")
            driver.quit()
            return None
    except Exception as e:
        logger.error(f"❌ Failed to find presentation: {str(e)}")
        driver.quit()
        return None

# ✅ Download the PDF
def download_pdf(pdf_url, company_symbol, doc_type="document"):
    if not pdf_url:
        logger.error("❌ No PDF URL provided for download")
        return None

    folder = "pdfs"
    os.makedirs(folder, exist_ok=True)
    pdf_path = os.path.join(folder, f"{company_symbol}_{doc_type}.pdf")
    
    logger.info(f"📥 Starting PDF download...")
    logger.info(f"   📍 URL: {pdf_url}")
    logger.info(f"   📁 Save path: {pdf_path}")
    logger.info(f"   🏢 Company: {company_symbol}")
    logger.info(f"   📄 Document type: {doc_type}")

    headers = {"User-Agent": "Mozilla/5.0"}

    try:
        logger.info("🌐 Sending HTTP request...")
        response = requests.get(pdf_url, headers=headers, stream=True)
        response.raise_for_status()
        
        file_size = int(response.headers.get('content-length', 0))
        logger.info(f"📊 File size: {file_size} bytes ({file_size/1024/1024:.2f} MB)")
        
        logger.info("💾 Writing file to disk...")
        downloaded_size = 0
        with open(pdf_path, "wb") as file:
            for chunk in response.iter_content(chunk_size=8192):
                file.write(chunk)
                downloaded_size += len(chunk)
                if file_size > 0:
                    progress = (downloaded_size / file_size) * 100
                    if downloaded_size % (1024 * 1024) == 0:  # Log every MB
                        logger.info(f"📥 Download progress: {progress:.1f}% ({downloaded_size/1024/1024:.2f} MB)")
        
        logger.info(f"✅ PDF downloaded successfully!")
        logger.info(f"   📁 File saved at: {pdf_path}")
        logger.info(f"   📊 Final size: {os.path.getsize(pdf_path)} bytes")
        
        return pdf_path
    except Exception as e:
        logger.error(f"❌ PDF download failed: {str(e)}")
        return None

# ✅ Extract text from the downloaded PDF
def extract_text_from_pdf(pdf_path):
    logger.info(f"📖 Starting PDF text extraction...")
    logger.info(f"   📁 PDF path: {pdf_path}")
    
    if not os.path.exists(pdf_path):
        logger.error(f"❌ PDF file not found: {pdf_path}")
        return None
    
    file_size = os.path.getsize(pdf_path)
    logger.info(f"📊 PDF file size: {file_size} bytes ({file_size/1024/1024:.2f} MB)")
    
    text = ""
    try:
        logger.info("🔓 Opening PDF with PyMuPDF...")
        with fitz.open(pdf_path) as doc:
            total_pages = len(doc)
            logger.info(f"📄 Total pages in PDF: {total_pages}")
            
            for page_num, page in enumerate(doc, 1):
                logger.info(f"📖 Processing page {page_num}/{total_pages}...")
                page_text = page.get_text("text")
                page_text_length = len(page_text)
                logger.info(f"   📝 Page {page_num} text length: {page_text_length} characters")
                
                cleaned = "\n".join(
                    [line.strip() for line in page_text.split("\n") if line.strip()]
                )
                cleaned_length = len(cleaned)
                logger.info(f"   🧹 Page {page_num} cleaned length: {cleaned_length} characters")
                
                text += cleaned + "\n"
                
                if page_num % 10 == 0 or page_num == total_pages:
                    current_total = len(text)
                    logger.info(f"📊 Progress: {page_num}/{total_pages} pages, Total text: {current_total} characters")
        
        final_text_length = len(text.strip())
        logger.info(f"✅ PDF text extraction completed!")
        logger.info(f"   📊 Total extracted text: {final_text_length} characters")
        logger.info(f"   📊 Total extracted text: {final_text_length/1024:.2f} KB")
        
        return text.strip()
    except Exception as e:
        logger.error(f"❌ PDF text extraction failed: {str(e)}")
        return None

# ✅ Chunk Text
def chunk_text(text, max_chars=4000):
    logger.info(f"✂️ Starting text chunking...")
    logger.info(f"   📊 Input text length: {len(text)} characters")
    logger.info(f"   📏 Max chunk size: {max_chars} characters")
    
    if not text:
        logger.warning("⚠️ No text provided for chunking")
        return []
    
    chunks = []
    remaining_text = text
    
    chunk_num = 1
    while len(remaining_text) > max_chars:
        logger.info(f"✂️ Creating chunk {chunk_num}...")
        
        # Find a good split point (end of sentence)
        split_at = remaining_text.rfind(".", 0, max_chars)
        if split_at == -1:
            # If no period found, try space
            split_at = remaining_text.rfind(" ", 0, max_chars)
            if split_at == -1:
                split_at = max_chars
                logger.info(f"   ⚠️ No natural break point found, forcing split at {max_chars}")
        
        chunk = remaining_text[:split_at+1].strip()
        chunk_length = len(chunk)
        
        if chunk:
            chunks.append(chunk)
            logger.info(f"   ✅ Chunk {chunk_num} created: {chunk_length} characters")
            logger.info(f"   📝 Chunk {chunk_num} preview: {chunk[:100]}...")
        else:
            logger.warning(f"   ⚠️ Chunk {chunk_num} is empty, skipping")
        
        remaining_text = remaining_text[split_at+1:].strip()
        chunk_num += 1
    
    # Add remaining text as last chunk
    if remaining_text.strip():
        final_chunk_length = len(remaining_text.strip())
        chunks.append(remaining_text.strip())
        logger.info(f"   ✅ Final chunk {chunk_num} created: {final_chunk_length} characters")
        logger.info(f"   📝 Final chunk preview: {remaining_text.strip()[:100]}...")
    
    logger.info(f"✅ Text chunking completed!")
    logger.info(f"   📊 Total chunks created: {len(chunks)}")
    for i, chunk in enumerate(chunks, 1):
        logger.info(f"   📄 Chunk {i}: {len(chunk)} characters")
    
    return chunks

# ✅ Generate Analysis using Groq API
def analyze_text_with_groq(text, doc_type, retries=5, backoff=5):
    logger.info(f"🤖 Starting Groq API analysis...")
    logger.info(f"   📄 Document type: {doc_type}")
    logger.info(f"   📊 Input text length: {len(text)} characters")
    
    if not text or len(text.strip()) == 0:
        logger.error("❌ Empty or invalid text provided for analysis")
        raise ValueError("Empty or invalid text provided")
    
    max_text_length = 32000
    if len(text) > max_text_length:
        logger.warning(f"⚠️ Text too long ({len(text)} chars), truncating to {max_text_length} chars")
        text = text[:max_text_length] + "... [truncated]"
        logger.info(f"   📏 Truncated text length: {len(text)} characters")
    
    # Create structured prompt for the 4 key points
    system_prompt = f"""You are a senior financial analyst with expertise in analyzing corporate documents. Provide comprehensive, detailed insights from this {doc_type} in the following structured format:

1. Current Quarter Results Summary: 
   Provide a detailed overview of financial performance including revenue, profit margins, key metrics, growth rates, and significant achievements. Include specific numbers, percentages, and comparisons with previous quarters where available. Explain what drove the results and any notable trends.

2. Key Challenges and Risks: 
   Identify and elaborate on both short-term (next 3-6 months) and long-term (next 1-2 years) business challenges and risks. Include operational challenges, market risks, competitive pressures, regulatory concerns, and financial risks. Provide specific examples and potential impact assessments.

3. Future Projections: 
   Detail the company's growth outlook, strategic initiatives, expansion plans, and market positioning. Include revenue projections, market share expectations, new product launches, geographic expansion, and investment plans. Discuss the company's competitive advantages and how they plan to maintain or improve their market position.

4. Final Verdict: 
   Provide a comprehensive investment recommendation based on the analysis. Include risk-reward assessment, target price considerations, investment timeline, and key factors that could influence the investment decision. Give a clear buy/hold/sell recommendation with detailed reasoning.

Keep each section comprehensive and detailed, providing actionable insights that would be valuable for investors and financial analysts. Use specific examples and data points where available."""

    logger.info(f"📝 System prompt created for {doc_type}")
    logger.info(f"📝 System prompt length: {len(system_prompt)} characters")

    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": GROQ_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Analyze this {doc_type} and provide structured insights:\n\n{text}"}
        ],
        "max_tokens": 2500,
        "temperature": 0.2
    }

    logger.info(f"🚀 Sending request to Groq API...")
    logger.info(f"   🤖 Model: {GROQ_MODEL}")
    logger.info(f"   🔥 Max tokens: {payload['max_tokens']}")
    logger.info(f"   🌡️ Temperature: {payload['temperature']}")
    logger.info(f"   📊 Total payload size: {len(str(payload))} characters")

    for attempt in range(retries):
        logger.info(f"🔄 API attempt {attempt + 1}/{retries}")
        try:
            start_time = time.time()
            logger.info(f"🌐 Sending HTTP POST request to: {GROQ_API_URL}")
            
            resp = requests.post(GROQ_API_URL, json=payload, headers=headers, timeout=60)
            request_time = time.time() - start_time
            
            logger.info(f"📡 Response received in {request_time:.2f} seconds")
            logger.info(f"📊 Response status code: {resp.status_code}")
            logger.info(f"📊 Response headers: {dict(resp.headers)}")
            
            if resp.status_code == 400:
                error_detail = resp.json() if resp.headers.get('content-type', '').startswith('application/json') else resp.text
                logger.error(f"❌ Bad Request (400): {error_detail}")
                
                # Try to fix common issues
                if "model" in str(error_detail).lower() or "not found" in str(error_detail).lower():
                    logger.info("🔄 Trying fallback models...")
                    # Try fallback models
                    for fallback_model in GROQ_FALLBACK_MODELS:
                        logger.info(f"🔄 Trying fallback model: {fallback_model}")
                        payload["model"] = fallback_model
                        try:
                            resp = requests.post(GROQ_API_URL, json=payload, headers=headers, timeout=60)
                            if resp.status_code == 200:
                                logger.info(f"✅ Success with fallback model: {fallback_model}")
                                data = resp.json()
                                if "choices" in data and len(data["choices"]) > 0:
                                    content = data["choices"][0]["message"]["content"].strip()
                                    logger.info(f"✅ Analysis completed successfully!")
                                    logger.info(f"   📊 Response content length: {len(content)} characters")
                                    return content
                        except Exception as e:
                            logger.warning(f"⚠️ Fallback model {fallback_model} failed: {str(e)}")
                            continue
                    
                    # If all fallbacks fail, raise error
                    raise Exception(f"All models failed. Last error: {error_detail}")
                    
                elif "length" in str(error_detail).lower() or "token" in str(error_detail).lower():
                    logger.warning("⚠️ Text too long, truncating more aggressively...")
                    # Text too long, truncate more aggressively
                    text = text[:16000] + "... [truncated]"
                    payload["messages"][1]["content"] = f"Analyze this {doc_type} and provide structured insights:\n\n{text}"
                    logger.info(f"🔄 Truncating text to {len(text)} characters")
                    continue
                else:
                    raise Exception(f"Bad Request: {error_detail}")
                    
            elif resp.status_code == 429:
                wait = backoff * (attempt + 1)
                logger.warning(f"⚠️ Rate limit hit, waiting {wait}s before retry...")
                time.sleep(wait)
                continue
            elif resp.status_code == 401:
                logger.error("❌ Unauthorized: Check your Groq API key")
                raise Exception("❌ Unauthorized: Check your Groq API key")
            elif resp.status_code == 403:
                logger.error("❌ Forbidden: API key may be invalid or expired")
                raise Exception("❌ Forbidden: API key may be invalid or expired")
            elif resp.status_code >= 500:
                logger.warning(f"⚠️ Server error {resp.status_code}, retrying...")
                time.sleep(backoff * (attempt + 1))
                continue
                
            resp.raise_for_status()
            data = resp.json()
            
            if "choices" not in data or len(data["choices"]) == 0:
                logger.error("❌ Invalid response format from Groq API")
                raise Exception("❌ Invalid response format from Groq API")
            
            content = data["choices"][0]["message"]["content"].strip()
            logger.info(f"✅ Analysis completed successfully!")
            logger.info(f"   📊 Response content length: {len(content)} characters")
            logger.info(f"   📊 Response content preview: {content[:200]}...")
            
            return content
            
        except requests.exceptions.RequestException as e:
            if attempt == retries - 1:  # Last attempt
                logger.error(f"❌ Request failed after {retries} attempts: {str(e)}")
                raise Exception(f"❌ Request failed after {retries} attempts: {str(e)}")
            logger.warning(f"⚠️ Request attempt {attempt + 1} failed: {e}")
            time.sleep(backoff * (attempt + 1))
            continue
        except Exception as e:
            if attempt == retries - 1:  # Last attempt
                logger.error(f"❌ Failed after {retries} attempts: {str(e)}")
                raise Exception(f"❌ Failed after {retries} attempts: {str(e)}")
            logger.warning(f"⚠️ Attempt {attempt + 1} failed: {e}")
            time.sleep(backoff * (attempt + 1))
            continue

    logger.error("❌ Failed after multiple retries")
    raise Exception("❌ Failed after multiple retries")

# ✅ Analyze Full PDF
def analyze_pdf_text(pdf_text, doc_type):
    logger.info(f"📊 Starting full PDF analysis...")
    logger.info(f"   📄 Document type: {doc_type}")
    logger.info(f"   📊 Total PDF text length: {len(pdf_text)} characters")
    
    try:
        if not pdf_text or len(pdf_text.strip()) == 0:
            logger.error("❌ No text content to analyze")
            raise ValueError("No text content to analyze")
        
        logger.info("✂️ Starting text chunking...")
        chunks = chunk_text(pdf_text, max_chars=4000)
        
        if not chunks:
            logger.error("❌ No text chunks created for analysis")
            raise ValueError("No text chunks created for analysis")
        
        logger.info(f"🔄 Starting analysis of {len(chunks)} chunks...")
        all_summaries = []

        for i, chunk in enumerate(chunks, start=1):
            logger.info(f"🔹 Analyzing chunk {i}/{len(chunks)}...")
            logger.info(f"   📊 Chunk {i} size: {len(chunk)} characters")
            try:
                start_time = time.time()
                summary = analyze_text_with_groq(chunk, doc_type)
                analysis_time = time.time() - start_time
                
                if summary:
                    all_summaries.append(summary)
                    logger.info(f"   ✅ Chunk {i} analysis completed in {analysis_time:.2f}s")
                    logger.info(f"   📊 Chunk {i} summary length: {len(summary)} characters")
                else:
                    logger.warning(f"⚠️ Chunk {i} returned empty summary")
            except Exception as e:
                logger.error(f"❌ Error analyzing chunk {i}: {e}")
                # Continue with other chunks instead of failing completely
                continue

        if not all_summaries:
            logger.error("❌ No summaries generated from any chunks")
            raise Exception("No summaries generated from any chunks")

        # Final synthesis
        logger.info("🔄 Starting final synthesis...")
        logger.info(f"   📊 Total summaries to combine: {len(all_summaries)}")
        
        combined_text = "\n\n".join(all_summaries)
        logger.info(f"   📊 Combined text length: {len(combined_text)} characters")
        
        if len(combined_text) > 8000:  # Limit for final synthesis
            logger.warning(f"⚠️ Combined text too long ({len(combined_text)} chars), truncating to 8000 chars")
            combined_text = combined_text[:8000] + "... [truncated for synthesis]"
            logger.info(f"   📏 Truncated combined text length: {len(combined_text)} characters")
        
        logger.info("🤖 Sending combined text for final synthesis...")
        start_time = time.time()
        final_summary = analyze_text_with_groq(
            f"Here are multiple summaries from a {doc_type}:\n\n{combined_text}\n\nProvide a single clear structured summary with the 4 key points as requested.",
            doc_type
        )
        synthesis_time = time.time() - start_time
        
        logger.info(f"✅ Final synthesis completed in {synthesis_time:.2f}s!")
        logger.info(f"   📊 Final summary length: {len(final_summary)} characters")
        logger.info(f"   📊 Final summary preview: {final_summary[:200]}...")
        
        return final_summary
        
    except Exception as e:
        logger.error(f"❌ Error in analyze_pdf_text: {e}")
        raise Exception(f"Failed to analyze PDF text: {str(e)}")

@app.route('/')
def index():
    logger.info("🌐 Main page accessed")
    return render_template('index.html')

@app.route('/analyze', methods=['POST'])
def analyze():
    start_time = time.time()
    logger.info("🚀 Analysis request received")
    
    try:
        data = request.get_json()
        company_symbol = data.get('company_symbol', '').upper()
        doc_type = data.get('doc_type', 'concall')
        
        logger.info(f"📊 Analysis parameters:")
        logger.info(f"   🏢 Company symbol: {company_symbol}")
        logger.info(f"   📄 Document type: {doc_type}")
        
        if not company_symbol:
            logger.warning("⚠️ Empty company symbol provided")
            return jsonify({'error': 'Please enter a valid company symbol'}), 400
        
        # Get PDF link based on document type
        logger.info(f"🔍 Step 1: Finding PDF document...")
        if doc_type == 'concall':
            pdf_url = get_concall_pdf_link(company_symbol)
            doc_type_name = "conference call transcript"
        else:
            pdf_url = get_presentation_pdf_link(company_symbol)
            doc_type_name = "investor presentation"
        
        if not pdf_url:
            logger.error(f"❌ No recent {doc_type_name} found for {company_symbol}")
            return jsonify({'error': f'No recent {doc_type_name} found for {company_symbol}'}), 404
        
        # Download PDF
        logger.info(f"📥 Step 2: Downloading PDF...")
        pdf_path = download_pdf(pdf_url, company_symbol, doc_type)
        if not pdf_path:
            logger.error("❌ Failed to download PDF")
            return jsonify({'error': 'Failed to download PDF'}), 500
        
        # Extract text
        logger.info(f"📖 Step 3: Extracting text from PDF...")
        pdf_text = extract_text_from_pdf(pdf_path)
        if not pdf_text:
            logger.error("❌ No text could be extracted from the PDF")
            return jsonify({'error': 'No text could be extracted from the PDF'}), 500
        
        # Analyze text
        logger.info(f"🤖 Step 4: Analyzing text with AI...")
        insights = analyze_pdf_text(pdf_text, doc_type_name)
        
        total_time = time.time() - start_time
        logger.info(f"✅ Analysis completed successfully in {total_time:.2f} seconds!")
        logger.info(f"   🏢 Company: {company_symbol}")
        logger.info(f"   📄 Document: {doc_type_name}")
        logger.info(f"   📊 Insights length: {len(insights)} characters")
        logger.info(f"   ⏱️ Total processing time: {total_time:.2f} seconds")
        
        return jsonify({
            'success': True,
            'insights': insights,
            'company_symbol': company_symbol,
            'doc_type': doc_type_name,
            'processing_time': f"{total_time:.2f}s"
        })
        
    except Exception as e:
        total_time = time.time() - start_time
        logger.error(f"❌ Analysis failed after {total_time:.2f} seconds: {str(e)}")
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    logger.info("🚀 Starting Financial Document Analyzer Flask Application")
    logger.info(f"🤖 Using Groq model: {GROQ_MODEL}")
    logger.info(f"🔑 API key configured: {'Yes' if GROQ_API_KEY else 'No'}")
    app.run(debug=True, host='0.0.0.0', port=5001) 