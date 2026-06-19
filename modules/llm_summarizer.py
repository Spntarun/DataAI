import json
import os
import time
import logging
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def generate_summary(metadata, analysis, user_prompt=None):
    logger.info("Generating LLM summary via Groq")
    
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return {"error": "GROQ_API_KEY not found in environment variables."}

    client = Groq(api_key=api_key)
    
    # Prepare User specific instruction
    user_context = f"\n### USER SPECIFIC FOCUS/PROMPT:\n{user_prompt}\n" if user_prompt else ""
    
    # Prepare Data for Prompt
    # We need to condense the stats to ensure it fits in token limit
    brief_numeric = {}
    for col, stats in analysis['numeric'].items():
        brief_numeric[col] = {
            "mean": stats['mean'],
            "median": stats['median'],
            "min": stats['min'],
            "max": stats['max'],
            "missing_pct": stats['missing_pct'],
            "outliers": stats['outlier_count']
        }
    
    brief_categorical = {}
    for col, stats in analysis['categorical'].items():
        brief_categorical[col] = {
            "unique": stats['unique_count'],
            "top_vals": [f"{v['value']} ({v['pct']}%)" for v in stats['top_five'][:3]]
        }
        
    brief_overall = analysis['overall']
    
    prompt = f"""
    You are a Senior Data Scientist analyzing a dataset titled "{metadata['filename']}".
    The dataset has {metadata['total_rows']} total rows and {metadata['columns']} columns.
    {user_context}
    ### Columns Metadata:
    {json.dumps(metadata['column_types'], indent=2)}
    
    ### Key Statistical Overview:
    - Numeric Stats: {json.dumps(brief_numeric, indent=2)}
    - Categorical Trends: {json.dumps(brief_categorical, indent=2)}
    - Overall Integrity: {json.dumps(brief_overall, indent=2)}
    
    ### Correlations:
    {json.dumps(analysis.get('correlations', {}), indent=2)}
    
    ### INSTRUCTIONS:
    Analyze the above data and provide a deep, human-readable summary. 
    Return ONLY a valid JSON object with the following structure:
    {{
      "executive_summary": "3-4 sentence overview of what this dataset represents and its overall quality",
      "key_insights": ["Insight 1", "Insight 2", ...],
      "data_quality_report": "2-3 sentences covering missing data, duplicates, outliers, and overall reliability",
      "column_narratives": {{ "col_name": "1-2 sentence explanation" }},
      "anomalies_detected": ["Description of any unusual pattern"],
      "recommendations": ["Actionable recommendation 1", ...],
      "business_questions": ["Sample question this data could help answer"]
    }}
    
    Focus on finding hidden stories in the data. Be professional, insightful, and concise. 
    Do not add any text before or after the JSON.
    """

    def call_api():
        try:
            chat_completion = client.chat.completions.create(
                messages=[
                    {
                        "role": "system",
                        "content": "You are a professional AI data scientist. Provide only JSON output."
                    },
                    {
                        "role": "user",
                        "content": prompt,
                    }
                ],
                model="meta-llama/llama-4-scout-17b-16e-instruct",
                temperature=0.3,
                max_tokens=2048,
                response_format={"type": "json_object"}
            )
            return chat_completion.choices[0].message.content
        except Exception as e:
            logger.error(f"Groq API Error: {str(e)}")
            raise e

    # Retry Mechanism
    max_retries = 2
    for attempt in range(max_retries):
        try:
            response_text = call_api()
            # Parse JSON
            summary_dict = json.loads(response_text)
            return summary_dict
        except Exception as e:
            if attempt < max_retries - 1:
                logger.warning(f"Attempt {attempt+1} failed. Retrying in 2s...")
                time.sleep(2)
            else:
                return {
                    "error": "Failed to generate AI summary after several attempts.",
                    "details": str(e),
                    "executive_summary": "AI summary currently unavailable due to API connectivity issues.",
                    "key_insights": ["Error connecting to Groq API. Please check your API key and quota."],
                    "data_quality_report": "Unable to generate quality report.",
                    "column_narratives": {},
                    "anomalies_detected": ["Connectivity error."],
                    "recommendations": ["Try again later."],
                    "business_questions": []
                }
