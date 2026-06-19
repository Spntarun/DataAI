import pandas as pd
import numpy as np
import chardet
import os
import re
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def detect_encoding(file_path):
    with open(file_path, 'rb') as f:
        raw_data = f.read(10000)
    result = chardet.detect(raw_data)
    return result['encoding'] or 'utf-8'

def clean_numeric(val):
    if pd.isna(val) or val == '':
        return np.nan
    if isinstance(val, (int, float)):
        return val
    # Remove currency, commas, %, and whitespace
    clean_val = re.sub(r'[^\d\.\-]', '', str(val).replace(',', ''))
    try:
        return float(clean_val)
    except (ValueError, TypeError):
        return np.nan

def process_file(file_path, original_filename):
    logger.info(f"Processing file: {original_filename}")
    
    ext = os.path.splitext(original_filename)[1].lower()
    
    try:
        if ext == '.csv':
            encoding = detect_encoding(file_path)
            # Try to handle merged headers/metadata by looking for the first row with enough columns
            df = pd.read_csv(file_path, encoding=encoding, sep=None, engine='python')
        elif ext in ['.xlsx', '.xls']:
            df = pd.read_excel(file_path)
        else:
            raise ValueError("Unsupported file format.")
            
        # Basic Validation
        if df.empty:
            raise ValueError("The uploaded file is empty.")
        
        # Sampling for very tall datasets
        total_rows = len(df)
        sampled = False
        if total_rows > 100000:
            df = df.sample(n=100000, random_state=42)
            sampled = True
            logger.info(f"Dataset sampled to 100,000 rows (Original: {total_rows})")

        # Limiting width
        total_cols = len(df.columns)
        if total_cols > 50:
            df = df.iloc[:, :50]
            logger.info(f"Dataset limited to first 50 columns (Original: {total_cols})")

        # Validation: At least 2 columns and 5 rows
        if len(df.columns) < 2:
            raise ValueError("The dataset must have at least 2 columns.")
        if len(df) < 5:
            # If original was > 5 but sample is empty (shouldn't happen with 100k)
            raise ValueError("The dataset must have at least 5 rows.")

        # Clean Column Names
        df.columns = [re.sub(r'\W+', '_', str(c)).strip('_').lower() for c in df.columns]
        
        # Identify and Coerce Types
        column_types = {}
        warnings = []
        
        for col in df.columns:
            # Skip all-null columns
            if df[col].isnull().all():
                warnings.append(f"Column '{col}' is entirely empty and will be skipped.")
                df.drop(columns=[col], inplace=True)
                continue

            # Try cleaning numeric strings (currency, commas, %)
            # Check if majority of values look like they could be numeric
            sample_vals = df[col].dropna().head(100).astype(str)
            numeric_like = sample_vals.apply(lambda x: bool(re.search(r'[\d\.\-\%\$₹£,]', x))).mean() > 0.8
            
            if numeric_like:
                temp_numeric = df[col].apply(clean_numeric)
                if temp_numeric.notnull().mean() > 0.5: # If more than 50% successfully converted
                    df[col] = temp_numeric

            # Type Coercion
            if pd.api.types.is_numeric_dtype(df[col]):
                # Check for High Cardinality IDs (e.g. user_id, order_id)
                unique_ratio = df[col].nunique() / len(df)
                if unique_ratio > 0.9 and len(df) > 100:
                   column_types[col] = "categorical" # Treat ID as categorical/text to avoid invalid stats
                else:
                    column_types[col] = "numeric"
            elif pd.api.types.is_datetime64_any_dtype(df[col]):
                column_types[col] = "datetime"
            else:
                # Try Date conversion
                try:
                    df[col] = pd.to_datetime(df[col], errors='coerce', infer_datetime_format=True)
                    if df[col].notnull().mean() > 0.6:
                         column_types[col] = "datetime"
                    else:
                        raise ValueError("Not a date")
                except:
                    # Fallback to categorical
                    df[col] = df[col].astype(str).str.strip()
                    column_types[col] = "categorical"
                    
            # Single-value warning (low variance)
            if df[col].nunique() == 1:
                warnings.append(f"Column '{col}' has only one unique value.")

        metadata = {
            "filename": original_filename,
            "total_rows": total_rows,
            "processed_rows": len(df),
            "columns": len(df.columns),
            "column_types": column_types,
            "preview": df.head(5).replace({np.nan: None}).to_dict(orient='records'),
            "warnings": warnings,
            "sampled": sampled,
            "dataframe": df
        }
        
        return metadata

    except Exception as e:
        logger.error(f"Error in file_handler: {str(e)}")
        raise e
