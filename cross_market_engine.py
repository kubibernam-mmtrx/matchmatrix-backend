import pandas as pd

# Excel yükle
df = pd.read_excel("Analiz.xlsx")
df = df.copy()

# 5 haneli kod oluştur
df["CODE"] = (
    df["MS_KOD_1"].astype(str) +
    df["MS_KOD_2"].astype(str) +
    df["MS_KOD_3"].astype(str) +
    df["MS_KOD_4"].astype(str) +
    df["MS_KOD_5"].astype(str)
)


def cross_market_analysis(market, pattern_type, pattern):

    pattern = str(pattern).zfill(5)

    if pattern_type == "full_code":
        matches = df[df["CODE"] == pattern]

    elif pattern_type == "LAST3":
        matches = df[df["CODE"].str[-3:] == pattern]

    elif pattern_type == "LAST2":
        matches = df[df["CODE"].str[-2:] == pattern]

    else:
        return {"error": "invalid pattern"}

    total = len(matches)

    if total == 0:
        return {
            "pattern": pattern,
            "total_matches": 0
        }

    # MS sonuçları
    result_counts = matches["MS_RESULT"].value_counts()

    distribution = {}

    for value, count in result_counts.items():
        percent = round((count / total) * 100, 2)
        distribution[str(value)] = percent

    best_prediction = max(distribution, key=distribution.get)

    return {
        "pattern": pattern,
        "total_matches": total,
        "best_prediction": best_prediction,
        "confidence": distribution[best_prediction],
        "distribution": distribution
    }

print(df["CODE"].head(20))