import os
import re
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# === 📌 CONFIG: FOLDER PATH ===
input_folder = r"C:\sam\Treepedia_Public-master\india_city_shapefiles\Nellore\shape\street_walkability_score_and_class_final"
output_folder = os.path.join(input_folder, "results")
os.makedirs(output_folder, exist_ok=True)

# === 📄 Flexible Regex Pattern ===
pattern = (
    r"street_id:\s*(\d+)\s+"
    r"point_id_range:\s*(\d+\s*-\s*\d+)\s+"
    r"total_number_of_streetlights:\s*(\d+)\s+"
    r"street_walkability_score:\s*([\d.]+)\s+"
    r"street_class:\s*(.+)"
)

all_records = []

# === 🔁 Read all .txt files ===
for filename in os.listdir(input_folder):
    if filename.lower().endswith(".txt"):
        filepath = os.path.join(input_folder, filename)
        with open(filepath, "r", encoding="utf-8") as file:
            content = file.read()
            matches = re.findall(pattern, content, flags=re.IGNORECASE)
            all_records.extend(matches)

# === 🧾 Create DataFrame ===
if not all_records:
    print("⚠️ No matching data found in the folder.")
else:
    df = pd.DataFrame(all_records, columns=[
        'Street_ID', 'Point_ID_Range', 'Street_Light_Count', 'Walkability_Score', 'Walkability_Class'
    ])
    df['Street_ID'] = df['Street_ID'].astype(int)
    df['Street_Light_Count'] = df['Street_Light_Count'].astype(int)
    df['Walkability_Score'] = df['Walkability_Score'].astype(float)

    # === 💾 Save CSV outputs ===
    df.to_csv(os.path.join(output_folder, "raw_data.csv"), index=False)
    df.describe().to_csv(os.path.join(output_folder, "summary.csv"))
    df[['Street_Light_Count', 'Walkability_Score']].corr().to_csv(os.path.join(output_folder, "correlation.csv"))
    df['Walkability_Class'].value_counts().to_csv(os.path.join(output_folder, "class_distribution.csv"))

    # === 📊 Plots ===
    plt.figure(figsize=(6, 4))
    sns.countplot(data=df, x='Walkability_Class', order=df['Walkability_Class'].value_counts().index, palette='Set2')
    plt.title('Walkability Class Distribution')
    plt.xticks(rotation=15)
    plt.tight_layout()
    plt.savefig(os.path.join(output_folder, 'walkability_class_dist.png'))
    plt.close()

    plt.figure(figsize=(6, 4))
    sns.histplot(df['Walkability_Score'], bins=10, color='blue')
    plt.title('Walkability Score Distribution')
    plt.tight_layout()
    plt.savefig(os.path.join(output_folder, 'walkability_score_histogram.png'))
    plt.close()

    plt.figure(figsize=(6, 4))
    sns.histplot(df['Street_Light_Count'], bins=10, color='orange')
    plt.title('Street Light Count Distribution')
    plt.tight_layout()
    plt.savefig(os.path.join(output_folder, 'street_light_histogram.png'))
    plt.close()

    plt.figure(figsize=(6, 5))
    sns.scatterplot(data=df, x='Street_Light_Count', y='Walkability_Score', hue='Walkability_Class', palette='Set1')
    plt.title('Street Lights vs Walkability Score')
    plt.tight_layout()
    plt.savefig(os.path.join(output_folder, 'scatter_lights_vs_score.png'))
    plt.close()

    plt.figure(figsize=(5, 4))
    sns.heatmap(df[['Street_Light_Count', 'Walkability_Score']].corr(), annot=True, cmap='coolwarm')
    plt.title('Correlation Heatmap')
    plt.tight_layout()
    plt.savefig(os.path.join(output_folder, 'correlation_heatmap.png'))
    plt.close()

    print(f"✅ Analysis completed. Results saved in: {output_folder}")
