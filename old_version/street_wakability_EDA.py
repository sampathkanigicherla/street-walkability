import os
import re
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# === ✅ CONFIG: FOLDER PATH ===
folder_path = r'C:\sam\Treepedia_Public-master\india_city_shapefiles\Nellore\shape\street_walkability_score_and_class'
output_folder = os.path.join(folder_path, 'street_walkability_analysis_output')
os.makedirs(output_folder, exist_ok=True)

# === 📄 STEP 1: Read and extract data ===
all_records = []

pattern = r"street_id: (\d+)\s+point_id_range: (\d+) - (\d+)\s+total_number_of_streetlights: (\d+)\s+street_walkability_score: ([\d.]+)\s+street_class: (.+)"

for filename in os.listdir(folder_path):
    filepath = os.path.join(folder_path, filename)
    if os.path.isfile(filepath) and filename.endswith('.txt'):
        with open(filepath, 'r') as file:
            content = file.read()
            matches = re.findall(pattern, content)
            all_records.extend(matches)

# === 🧾 STEP 2: Create DataFrame ===
df = pd.DataFrame(all_records, columns=[
    'Street_ID', 'Point_ID_Start', 'Point_ID_End',
    'Street_Light_Count', 'Walkability_Score', 'Walkability_Class'
])

df['Street_ID'] = df['Street_ID'].astype(int)
df['Point_ID_Start'] = df['Point_ID_Start'].astype(int)
df['Point_ID_End'] = df['Point_ID_End'].astype(int)
df['Street_Light_Count'] = df['Street_Light_Count'].astype(int)
df['Walkability_Score'] = df['Walkability_Score'].astype(float)

# Save DataFrame to CSV
csv_path = os.path.join(output_folder, 'walkability_data.csv')
df.to_csv(csv_path, index=False)

# === 🔍 STEP 3: EDA and save summary ===
summary_file = os.path.join(output_folder, 'eda_summary.txt')
with open(summary_file, 'w', encoding='utf-8') as f:
    print("\n📋 Dataset Summary:")
    desc = df.describe()
    print(desc)
    f.write("📋 Dataset Summary:\n")
    f.write(desc.to_string() + "\n\n")

    print("\n🎯 Walkability Class Distribution:")
    class_dist = df['Walkability_Class'].value_counts()
    print(class_dist)
    f.write("🎯 Walkability Class Distribution:\n")
    f.write(class_dist.to_string() + "\n\n")

    print("\n📊 Correlation Matrix:")
    corr = df[['Street_Light_Count', 'Walkability_Score']].corr()
    print(corr)
    f.write("📊 Correlation Matrix:\n")
    f.write(corr.to_string() + "\n")

# === 📊 Visualizations ===

# Walkability Class Bar Plot
plt.figure(figsize=(6, 4))
sns.countplot(data=df, x='Walkability_Class', order=df['Walkability_Class'].value_counts().index, palette='Set2')
plt.title('Walkability Class Distribution')
plt.xticks(rotation=15)
plt.tight_layout()
plt.savefig(os.path.join(output_folder, 'walkability_class_distribution.png'))
plt.show()

# Histograms
fig, axs = plt.subplots(1, 2, figsize=(12, 4))
sns.histplot(df['Street_Light_Count'], bins=10, ax=axs[0], color='orange')
axs[0].set_title('Street Light Count Distribution')
sns.histplot(df['Walkability_Score'], bins=10, ax=axs[1], color='blue')
axs[1].set_title('Walkability Score Distribution')
plt.tight_layout()
plt.savefig(os.path.join(output_folder, 'histograms.png'))
plt.show()

# Scatter Plot
plt.figure(figsize=(6, 5))
sns.scatterplot(data=df, x='Street_Light_Count', y='Walkability_Score', hue='Walkability_Class', palette='Set1')
plt.title('Street Light Count vs Walkability Score')
plt.tight_layout()
plt.savefig(os.path.join(output_folder, 'scatterplot_light_vs_score.png'))
plt.show()

# Heatmap
plt.figure(figsize=(6, 4))
sns.heatmap(df[['Street_Light_Count', 'Walkability_Score']].corr(), annot=True, cmap='coolwarm')
plt.title('Correlation Heatmap')
plt.tight_layout()
plt.savefig(os.path.join(output_folder, 'correlation_heatmap.png'))
plt.show()

print(f"\n✅ All results saved in folder: {output_folder}")
