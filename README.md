# Auto Data Sense – Intelligent Table Summarizer 🚀

Auto Data Sense is a production-ready Flask application designed for non-technical users to perform deep statistical analysis and AI-powered data storytelling on CSV and Excel files.

## ✨ Key Features
- **AI Data Scientist**: Powered by `meta-llama/llama-4-scout-17b-16e-instruct` via Groq.
- **Smart Parsing**: Handles merged headers, currency formats, percentages, and commas.
- **Visual Intelligence**: Generates 15+ variations of charts (Bar, Hist, Box, Heatmap, Time-Series).
- **Deep Stats**: Outlier detection (IQR), Skewness, Kurtosis, and Correlation matrices.
- **Production Performance**: Handles datasets up to 1M+ rows and 100+ columns via sampling/capping.
- **Premium UI**: Modern glassmorphism dashboard inspired by high-end SaaS applications.

## 🛠️ Installation & Setup

### 1. Prerequisites
- Python 3.10+
- Groq API Key (Get it at [console.groq.com](https://console.groq.com/))

### 2. Clone and Install
```bash
git clone <repository_url>
cd auto_data_sense
pip install -r requirements.txt
```

### 3. Environment Configuration
Create a `.env` file from the example:
```bash
cp .env.example .env
```
Open `.env` and add your `GROQ_API_KEY`.

### 4. Run the Application
```bash
python app.py
```
Open [http://localhost:5000](http://localhost:5000) in your browser.

## 📁 Project Structure
- `app.py`: Main Flask application.
- `modules/`: Core logic (Parser, Analyzer, Visualizer, LLM Summarizer).
- `static/`: CSS/JS/Image Assets.
- `templates/`: Jinja2 HTML Layouts.
- `uploads/`: Temporary file storage.

## 🧠 AI Capabilities
The application uses Llama 4 Scout to:
- Generate an **Executive Summary** of the dataset's purpose.
- Extract **Key Insights** (e.g., "75% of revenue comes from 10% of customers").
- Create **Column Narratives** explaining what each variable signifies.
- Detecting **Anomalies** and providing **Actionable Recommendations**.

## 🛡️ Data Privacy
Files are processed locally on the server. AI summaries are generated using statistical metadata, not raw row-level data (for large datasets), ensuring privacy and efficiency.

---
*Built with ❤️ for Data Science by Auto Data Sense Team.*
