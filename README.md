# Health Misinformation Detector

An AI-powered tool to identify and debunk health-related misinformation using reliable medical sources and Google's Gemini AI.

## Features

- **AI-Powered Analysis**: Uses Google Gemini AI to analyze health claims
- **Multi-language Support**: Available in English and Spanish
- **File Upload Support**: Upload PDF files for analysis
- **Real-time Fact-checking**: Search trusted medical sources
- **Educational Poster Generation**: Create awareness posters
- **Interactive Dashboard**: Track analysis history and statistics
- **Health News Integration**: Latest health news updates

## Tech Stack

- **Frontend**: Streamlit
- **AI Model**: Google Gemini 1.5 Flash
- **File Processing**: PyPDF, Pillow
- **Data Processing**: Pandas
- **Web Scraping**: BeautifulSoup, Requests

## Setup

1. Clone the repository
2. Install dependencies: `pip install -r requirements.txt`
3. Set up your Gemini API key
4. Run the app: `streamlit run stream.py`

## Deployment

This app is designed to be deployed on Streamlit Cloud. Make sure to:

- Set up your `GEMINI_API_KEY` in Streamlit Cloud secrets
- Ensure all dependencies are listed in `requirements.txt`

## Usage

1. Enter health-related content or upload a PDF file
2. Click "Analyze for Misinformation"
3. Review the AI-generated analysis
4. Use the fact-checking feature for additional verification
5. Generate educational posters to share awareness

## Contributing

Feel free to submit issues and enhancement requests!
