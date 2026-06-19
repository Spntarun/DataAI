import pandas as pd
import numpy as np
from scipy.stats import skew, kurtosis
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def perform_analysis(metadata_dict):
    logger.info("Performing statistical analysis")
    df = metadata_dict['dataframe']
    column_types = metadata_dict['column_types']
    
    numeric_stats = {}
    categorical_stats = {}
    datetime_stats = {}
    
    for col, c_type in column_types.items():
        if c_type == 'numeric':
            col_data = df[col].dropna()
            if col_data.empty:
                continue
            
            # Outliers count logic
            q1 = col_data.quantile(0.25)
            q3 = col_data.quantile(0.75)
            iqr = q3 - q1
            lower_bound = q1 - 1.5 * iqr
            upper_bound = q3 + 1.5 * iqr
            outliers = col_data[(col_data < lower_bound) | (col_data > upper_bound)]
            
            # Top 3 High/Low with Indices
            sorted_data = df[col].sort_values(ascending=False).dropna()
            top_3 = sorted_data.head(3).to_dict() # {index: value}
            bottom_3 = sorted_data.tail(3).to_dict()
            
            numeric_stats[col] = {
                "count": int(col_data.count()),
                "mean": float(col_data.mean()),
                "median": float(col_data.median()),
                "mode": float(col_data.mode()[0]) if not col_data.mode().empty else None,
                "std": float(col_data.std()),
                "variance": float(col_data.var()),
                "min": float(col_data.min()),
                "max": float(col_data.max()),
                "range": float(col_data.max() - col_data.min()),
                "sum": float(col_data.sum()),
                "q1": float(q1),
                "q3": float(q3),
                "iqr": float(iqr),
                "skewness": float(skew(col_data)) if len(col_data) > 3 else 0,
                "kurtosis": float(kurtosis(col_data)) if len(col_data) > 3 else 0,
                "missing_count": int(df[col].isnull().sum()),
                "missing_pct": float((df[col].isnull().sum() / len(df)) * 100),
                "outlier_count": int(len(outliers)),
                "top_three": [{ "index": i, "value": v } for i, v in top_3.items()],
                "bottom_three": [{ "index": i, "value": v } for i, v in bottom_3.items()]
            }
            
        elif c_type == 'categorical':
            col_data = df[col].fillna("Missing") # To handle missing in top counts
            value_counts = col_data.value_counts()
            top_5 = value_counts.head(5).to_dict()
            
            categorical_stats[col] = {
                "unique_count": int(df[col].dropna().nunique()),
                "top_five": [
                    { "value": k, "count": int(v), "pct": float((v/len(df))*100) }
                    for k, v in top_5.items()
                ],
                "missing_count": int(df[col].isnull().sum()),
                "missing_pct": float((df[col].isnull().sum() / len(df)) * 100),
                "mode": str(df[col].mode()[0]) if not df[col].mode().empty else "N/A"
            }
            
        elif c_type == 'datetime':
            col_data = df[col].dropna()
            if col_data.empty:
                 continue
            
            datetime_stats[col] = {
                "earliest": col_data.min().strftime('%Y-%m-%d %H:%M:%S'),
                "latest": col_data.max().strftime('%Y-%m-%d %H:%M:%S'),
                "span_days": int((col_data.max() - col_data.min()).days),
                "most_freq_year": int(col_data.dt.year.mode()[0]) if not col_data.dt.year.mode().empty else None,
                "most_freq_month": int(col_data.dt.month.mode()[0]) if not col_data.dt.month.mode().empty else None,
                "missing_count": int(df[col].isnull().sum())
            }

    # Dataset-level stats
    total_missing = int(df.isnull().sum().sum())
    total_elements = df.size
    
    overall_stats = {
        "total_missing": total_missing,
        "missing_pct": float((total_missing / total_elements) * 100) if total_elements > 0 else 0,
        "duplicates": int(df.duplicated().sum()),
        "memory_usage_kb": float(df.memory_usage(deep=True).sum() / 1024),
        "total_rows": len(df),
        "total_cols": len(df.columns)
    }
    
    # Correlation Analysis
    correlations = {}
    num_cols = [c for c, t in column_types.items() if t == 'numeric' and c in df.columns]
    if len(num_cols) >= 2:
        corr_matrix = df[num_cols].corr()
        # Save matrix as a dict for metadata
        correlations["matrix"] = corr_matrix.replace({np.nan: None}).to_dict()
        
        # Finding top pairs
        corr_unstacked = corr_matrix.abs().unstack()
        corr_unstacked = corr_unstacked[corr_unstacked < 1.0].sort_values(ascending=False)
        
        if not corr_unstacked.empty:
            top_pair = corr_unstacked.index[0]
            bot_pair = corr_unstacked.index[-1]
            correlations["highest_pos"] = {
                "pair": list(top_pair),
                "val": float(corr_matrix.loc[top_pair[0], top_pair[1]])
            }
            correlations["highest_neg"] = {
                "pair": list(bot_pair),
                "val": float(corr_matrix.loc[bot_pair[0], bot_pair[1]])
            }

    return {
        "numeric": numeric_stats,
        "categorical": categorical_stats,
        "datetime": datetime_stats,
        "overall": overall_stats,
        "correlations": correlations
    }
