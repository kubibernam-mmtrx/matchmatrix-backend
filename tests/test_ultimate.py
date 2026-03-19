import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from ultimate_analyzer import UltimateAnalyzer

engine = UltimateAnalyzer("Analiz.xlsx")

result = engine.analyze("18866","SON3")

print("ANALIZ SONUCU")
print(result)

matches = engine.list_matches("18866","SON3","MS")

print("ILK MACLAR")
print(matches[:10])