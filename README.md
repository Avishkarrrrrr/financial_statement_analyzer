# Concall & Investor Presentation Analyzer

This project analyzes conference call transcripts and investor presentations from Indian companies using Groq's Llama 3 API.

## 🚀 Features

- **Investor Presentation Analyzer**: Scrapes and analyzes PPT files from Screener.in
- **Conference Call Analyzer**: Scrapes and analyzes transcript files from Screener.in
- **AI-Powered Insights**: Uses Groq's Llama 3 models for financial analysis
- **Streamlit Interface**: User-friendly web interface for easy analysis

## 📋 Prerequisites

- Python 3.8+
- Chrome/Chromium browser (for Selenium)
- Groq API key

## 🔧 Installation

1. **Clone the repository:**
   ```bash
   git clone <your-repo-url>
   cd concall_insights-main
   ```

2. **Create virtual environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables:**
   ```bash
   # On macOS/Linux:
   export GROQ_API_KEY="your_groq_api_key_here"
   
   # On Windows:
   set GROQ_API_KEY=your_groq_api_key_here
   
   # Or create a .env file (don't commit this!)
   echo "GROQ_API_KEY=your_groq_api_key_here" > .env
   ```

## 🎯 Usage

### Run Investor Presentation Analyzer:
```bash
streamlit run investor_presentation.py
```

### Run Conference Call Analyzer:
```bash
streamlit run concall.py
```

### Run Combined Analyzer:
```bash
streamlit run test.py
```

## 🔑 Getting Groq API Key

1. Visit [Groq Console](https://console.groq.com/)
2. Sign up/Login
3. Navigate to API Keys
4. Create a new API key
5. Copy the key and set it as environment variable

## 📁 Project Structure

```
concall_insights-main/
├── investor_presentation.py  # Investor presentation analyzer
├── concall.py               # Conference call analyzer  
├── test.py                  # Combined analyzer
├── requirements.txt         # Python dependencies
└── README.md               # This file
```

## ⚠️ Security Notes

- **Never commit API keys** to version control
- Use environment variables or `.env` files (add to .gitignore)
- The app will show an error if GROQ_API_KEY is not set

## 🐛 Troubleshooting

### Common Issues:

1. **"GROQ_API_KEY not set"**: Set the environment variable
2. **404 errors**: Check if the model names are correct
3. **PDF download fails**: Check internet connection
4. **Selenium errors**: Ensure Chrome/Chromium is installed

### Rate Limiting:
- Groq has rate limits; the app includes retry logic
- Consider using smaller models for high-volume usage

## 📝 License

This project is for educational purposes. Please respect the terms of service of Screener.in and Groq.

## 🤝 Contributing

Feel free to submit issues and enhancement requests! 