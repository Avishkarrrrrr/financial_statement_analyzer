# Financial Document Analyzer

A Flask-based web application that provides AI-powered insights from conference call transcripts and investor presentations using Groq's Llama 3 API.

## Features

- **Conference Call Analysis**: Analyze conference call transcripts for key business insights
- **Investor Presentation Analysis**: Extract insights from investor presentations
- **Structured Insights**: Get organized analysis in 4 key areas:
  1. Current Quarter Results Summary
  2. Key Challenges and Risks (Short-term and Long-term)
  3. Future Projections
  4. Final Verdict
- **Modern Web Interface**: Beautiful, responsive frontend with real-time analysis
- **Download Results**: Save insights as text files for offline use

## Prerequisites

- Python 3.8 or higher
- Chrome browser (for Selenium web scraping)
- Groq API key

## Installation

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd concall_insights-main
   ```

2. **Create a virtual environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**:
   Create a `.env` file in the root directory:
   ```env
   GROQ_API_KEY=your_groq_api_key_here
   ```

   Get your Groq API key from: https://console.groq.com/

5. **Install Chrome WebDriver**:
   The application uses Selenium with Chrome. Make sure Chrome is installed on your system.

## Usage

### Running the Flask App

1. **Start the application**:
   ```bash
   python app.py
   ```

2. **Open your browser** and navigate to:
   ```
   http://localhost:5001
   ```

3. **Use the application**:
   - Enter a company symbol (e.g., TCS, RELIANCE, INFY)
   - Select document type (Conference Call or Investor Presentation)
   - Click "Analyze" to get insights
   - Download results as text files

### Running the Original Streamlit Apps

If you prefer to use the original Streamlit applications:

- **Conference Call Analyzer**:
  ```bash
  streamlit run concall.py
  ```

- **Investor Presentation Analyzer**:
  ```bash
  streamlit run investor_presentation.py
  ```

## How It Works

1. **Document Discovery**: The app scrapes Screener.in to find the latest conference call transcripts or investor presentations
2. **PDF Download**: Downloads the PDF document to local storage
3. **Text Extraction**: Extracts readable text from the PDF using PyMuPDF
4. **AI Analysis**: Sends text chunks to Groq's Llama 3 API for analysis
5. **Insight Generation**: Combines multiple analyses into structured insights covering the 4 key areas
6. **Results Display**: Presents formatted results in a user-friendly interface

## API Endpoints

- `GET /`: Main application interface
- `POST /analyze`: Analyze documents and return insights

## Configuration

### Environment Variables

- `GROQ_API_KEY`: Your Groq API key (required)
- `FLASK_ENV`: Set to 'development' for debug mode

### Groq Models

The application uses the following models in order of preference:
- `llama3-70b-8192` (primary)
- `llama3-8b-8192` (fallback)
- `mixtral-8x7b-32768` (fallback)

## Troubleshooting

### Common Issues

1. **"GROQ_API_KEY not set"**:
   - Ensure you have a `.env` file with your API key
   - Restart the application after adding the key

2. **"No documents found"**:
   - Check if the company symbol is correct
   - Verify the company has recent conference calls or presentations
   - Try different company symbols

3. **"Failed to download PDF"**:
   - Check your internet connection
   - The document might be temporarily unavailable

4. **"Analysis failed"**:
   - Verify your Groq API key is valid
   - Check if you have sufficient API credits
   - Try again later if rate limited

### Performance Tips

- Analysis typically takes 2-5 minutes depending on document size
- Larger documents are automatically chunked for better processing
- Results are cached in the session for faster access

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License.

## Support

For issues and questions:
1. Check the troubleshooting section above
2. Review the console logs for detailed error messages
3. Ensure all dependencies are properly installed
4. Verify your Groq API key is valid and has sufficient credits 