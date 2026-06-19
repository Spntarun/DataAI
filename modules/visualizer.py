import matplotlib
matplotlib.use('Agg') # Thread-safe non-interactive backend
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import numpy as np
import os
import uuid
import time
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Professional Palette
PALETTE = ["#2563EB", "#10B981", "#F59E0B", "#EF4444", "#8B5CF6"]
sns.set_palette(PALETTE)

def generate_charts(metadata_dict, chart_dir):
    logger.info("Generating charts")
    df = metadata_dict['dataframe']
    column_types = metadata_dict['column_types']
    chart_paths = []
    
    # Create dir if not exists
    if not os.path.exists(chart_dir):
        os.makedirs(chart_dir)
        
    # Clean up old charts (> 1 hour)
    current_time = time.time()
    for f in os.listdir(chart_dir):
        f_path = os.path.join(chart_dir, f)
        if os.path.isfile(f_path) and current_time - os.path.getmtime(f_path) > 3600:
            try:
                os.remove(f_path)
            except:
                pass

    uid = str(uuid.uuid4())[:8]

    # Analysis category subsets
    cat_cols = [c for c, t in column_types.items() if t == 'categorical' and c in df.columns]
    num_cols = [c for c, t in column_types.items() if t == 'numeric' and c in df.columns]
    date_cols = [c for c, t in column_types.items() if t == 'datetime' and c in df.columns]

    # 1. BAR CHARTS (Top 3 categorical)
    for i, col in enumerate(cat_cols[:3]):
        plt.figure(figsize=(10, 6))
        counts = df[col].value_counts().head(10)
        sns.barplot(x=counts.index, y=counts.values, palette=PALETTE)
        plt.title(f"Top 10 Value Counts: {col}", fontsize=14, fontweight='bold')
        plt.xticks(rotation=45, ha='right')
        plt.ylabel("Frequency")
        plt.tight_layout()
        
        filename = f"{uid}_bar_{col}.png"
        path = os.path.join(chart_dir, filename)
        plt.savefig(path)
        plt.close()
        chart_paths.append(f"charts/{filename}")

    # 2. HISTOGRAMS (Top 4 numeric)
    for i, col in enumerate(num_cols[:4]):
        plt.figure(figsize=(10, 6))
        sns.histplot(df[col].dropna(), kde=True, color=PALETTE[i % len(PALETTE)])
        plt.title(f"Distribution of {col}", fontsize=14, fontweight='bold')
        plt.ylabel("Count")
        plt.tight_layout()
        
        filename = f"{uid}_hist_{col}.png"
        path = os.path.join(chart_dir, filename)
        plt.savefig(path)
        plt.close()
        chart_paths.append(f"charts/{filename}")

    # 3. PIE CHARTS (Categorical with <= 10 unique values, max 2)
    pie_count = 0
    for col in cat_cols:
        unique_vals = df[col].nunique()
        if unique_vals <= 10 and pie_count < 2:
            plt.figure(figsize=(8, 8))
            counts = df[col].value_counts()
            plt.pie(counts, labels=counts.index, autopct='%1.1f%%', colors=PALETTE, startangle=140)
            plt.title(f"Composition: {col}", fontsize=14, fontweight='bold')
            plt.tight_layout()
            
            filename = f"{uid}_pie_{col}.png"
            path = os.path.join(chart_dir, filename)
            plt.savefig(path)
            plt.close()
            chart_paths.append(f"charts/{filename}")
            pie_count += 1

    # 4. BOX PLOT (Combined numeric, normalized)
    if len(num_cols) > 0:
        plt.figure(figsize=(12, 6))
        # Normalize for comparison
        subset = df[num_cols].copy()
        for col in subset.columns:
            m = subset[col].mean()
            s = subset[col].std()
            if s > 0:
                subset[col] = (subset[col] - m) / s
            else:
                 subset[col] = 0
        
        # Melt for plotting
        melted = subset.melt()
        sns.boxplot(x='variable', y='value', data=melted, palette=PALETTE)
        plt.title("Z-Score Normalized Boxplot (Detecting Outliers)", fontsize=14, fontweight='bold')
        plt.xticks(rotation=45, ha='right')
        plt.tight_layout()
        
        filename = f"{uid}_boxplot_normalized.png"
        path = os.path.join(chart_dir, filename)
        plt.savefig(path)
        plt.close()
        chart_paths.append(f"charts/{filename}")

    # 5. HEATMAP (Numeric correlations)
    if len(num_cols) >= 2:
        plt.figure(figsize=(10, 8))
        corr = df[num_cols].corr()
        sns.heatmap(corr, annot=True, cmap="coolwarm", fmt=".2f", linewidths=0.5)
        plt.title("Correlation Heatmap", fontsize=14, fontweight='bold')
        plt.tight_layout()
        
        filename = f"{uid}_heatmap.png"
        path = os.path.join(chart_dir, filename)
        plt.savefig(path)
        plt.close()
        chart_paths.append(f"charts/{filename}")

    # 6. LINE CHART (Time series trends)
    if len(date_cols) > 0:
        col = date_cols[0]
        plt.figure(figsize=(12, 6))
        # Group by month if span is long, or day if short
        df_copy = df[[col]].dropna().copy()
        df_copy['count'] = 1
        
        # Time distribution
        time_span = (df_copy[col].max() - df_copy[col].min()).days
        if time_span > 365:
            resampled = df_copy.set_index(col).resample('M').count()
            label = "Monthly Trend"
        else:
            resampled = df_copy.set_index(col).resample('D').count()
            label = "Daily Trend"
        
        plt.plot(resampled.index, resampled['count'], marker='o', color=PALETTE[0], linestyle='-')
        plt.title(f"Time Series Trend: {col} ({label})", fontsize=14, fontweight='bold')
        plt.ylabel("Row Count")
        plt.xticks(rotation=45)
        plt.tight_layout()
        
        filename = f"{uid}_timeseries_{col}.png"
        path = os.path.join(chart_dir, filename)
        plt.savefig(path)
        plt.close()
        chart_paths.append(f"charts/{filename}")

    return chart_paths
