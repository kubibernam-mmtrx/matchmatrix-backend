import pandas as pd

df = pd.read_excel("Analiz.xlsx")

def analyze(code, market):

    filtered = df[df["code"] == code]

    total = len(filtered)

    if total == 0:
        return {"rate": 0, "matches": []}

    wins = len(filtered[filtered[market] == 1])

    rate = round((wins / total) * 100, 2)

    matches = filtered[["home", "away", market]].to_dict("records")

    return {
        "rate": rate,
        "total": total,
        "matches": matches
    }