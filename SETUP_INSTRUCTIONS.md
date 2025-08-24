# Setup Instructions for Financial Document Analyzer

## 🚀 Quick Start

### 1. Prerequisites
- Python 3.8 or higher
- Chrome browser installed
- Groq API key

### 2. Installation Steps

```bash
# Clone the repository (if not already done)
cd concall_insights-main

# Activate virtual environment
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp env_template.txt .env
# Edit .env file and add your GROQ_API_KEY
```

### 3. Get Groq API Key
1. Visit [Groq Console](https://console.groq.com/)
2. Sign up/Login
3. Navigate to API Keys
4. Create a new API key
5. Copy the key to your `.env` file

### 4. Run the Application

```bash
# Option 1: Use the startup script (recommended)
python3 run.py

# Option 2: Run directly
python3 app.py
```

### 5. Access the Application
Open your browser and go to: `http://localhost:5001`

## 🎯 How to Use

1. **Enter Company Symbol**: Type a company symbol (e.g., TCS, RELIANCE, INFY)
2. **Select Document Type**: Choose between:
   - Conference Call Transcript
   - Investor Presentation
3. **Click Analyze**: Wait for the AI analysis to complete
4. **View Results**: Get structured insights in 4 key areas:
   - Current Quarter Results Summary
   - Key Challenges and Risks
   - Future Projections
   - Final Verdict
5. **Download Results**: Save insights as text files

## 🔧 Troubleshooting

### Common Issues

**"GROQ_API_KEY not set"**
- Ensure `.env` file exists with your API key
- Restart the application after adding the key

**"No documents found"**
- Verify company symbol is correct
- Check if company has recent documents
- Try different company symbols

**"Failed to download PDF"**
- Check internet connection
- Document might be temporarily unavailable

**"Analysis failed"**
- Verify API key is valid
- Check API credits
- Try again later if rate limited

### Performance Notes
- Analysis typically takes 2-5 minutes
- Large documents are automatically chunked
- Results are formatted for easy reading

## 📁 File Structure

```
concall_insights-main/
├── app.py                 # Main Flask application
├── run.py                 # Startup script
├── demo.py                # Demo/testing script
├── templates/
│   └── index.html        # Frontend template
├── requirements.txt       # Python dependencies
├── env_template.txt      # Environment variables template
├── README.md             # Detailed documentation
└── SETUP_INSTRUCTIONS.md # This file
```

## 🌟 Features

- **Modern Web Interface**: Beautiful, responsive design
- **AI-Powered Analysis**: Uses Groq's Llama 3 models
- **Structured Insights**: Organized into 4 key areas
- **Download Results**: Save insights for offline use
- **Error Handling**: Comprehensive error messages
- **Mobile Friendly**: Works on all devices

## 🔒 Security Notes

- Never commit your `.env` file
- Keep your API key secure
- The app validates all inputs
- Uses environment variables for sensitive data

## 📞 Support

If you encounter issues:
1. Check the troubleshooting section above
2. Review console logs for detailed errors
3. Ensure all dependencies are installed
4. Verify your Groq API key is valid

## 🎉 Success!

Once everything is set up, you'll have a powerful financial document analyzer that provides:
- Quick insights from conference calls
- Analysis of investor presentations
- Structured financial analysis
- Professional-grade results

Happy analyzing! 📊✨ 