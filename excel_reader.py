import pandas as pd

file_path = "Analiz.xlsx"

df = pd.read_excel(file_path)

print(df.head())