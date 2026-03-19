import os
from typing import Optional

import pandas as pd


class UltimateAnalyzer:
    def __init__(self, excel_path: str = "Analiz.xlsx"):
        # backend klasörüne göre dosya yolunu çöz
        if not os.path.isabs(excel_path):
            base_dir = os.path.dirname(os.path.abspath(__file__))
            excel_path = os.path.join(base_dir, excel_path)

        self.df = pd.read_excel(excel_path)

        # Kolon adlarını standartlaştır
        self.df.columns = (
            self.df.columns
            .astype(str)
            .str.strip()
            .str.replace(" ", "_", regex=False)
            .str.upper()
        )

        # Kod kolonları
        self.code_cols = [
            "MS_KOD_1",
            "MS_KOD_2",
            "MS_KOD_3",
            "MS_KOD_4",
            "MS_KOD_5",
        ]

        missing_code_cols = [col for col in self.code_cols if col not in self.df.columns]
        if missing_code_cols:
            raise ValueError(f"Eksik kod kolonları: {missing_code_cols}")

        # FULL_CODE oluştur
        self.df["FULL_CODE"] = (
            self.df[self.code_cols]
            .fillna("")
            .astype(str)
            .agg("".join, axis=1)
            .str.strip()
        )

        self.df = self.df.copy()  # 🔥 performans fix

        # Tüm RESULT kolonları
        self.result_columns = [col for col in self.df.columns if col.endswith("_RESULT")]

    # --------------------------------------------------
    # KOD ANALİZİ
    # --------------------------------------------------
    def filter_matches(self, code: str, mode: str) -> pd.DataFrame:
        code = str(code).strip()
        mode = str(mode).strip().upper()

        if "FULL_CODE" not in self.df.columns:
            return pd.DataFrame()

        full_code = self.df["FULL_CODE"].fillna("").astype(str)

        if mode == "FULL":
            return self.df[full_code == code]

        if mode == "ILK3":
            return self.df[full_code.str[:3] == code[:3]]

        if mode == "SON2":
            return self.df[full_code.str[-2:] == code[-2:]]

        if mode == "SON3":
            return self.df[full_code.str[-3:] == code[-3:]]

        if mode == "SON4":
            return self.df[full_code.str[-4:] == code[-4:]]

        return pd.DataFrame()

    def analyze(self, code: str, mode: str = "FULL") -> dict:
        matches = self.filter_matches(code, mode)

        if matches.empty:
            return {}

        analysis = {}

        for col in self.result_columns:
            counts = matches[col].fillna("").astype(str).value_counts(normalize=True) * 100
            market_name = col.replace("_RESULT", "")

            analysis[market_name] = {
                str(key): round(float(value), 2)
                for key, value in counts.items()
                if str(key).strip() != ""
            }

        return analysis

    def list_matches(self, code: str, mode: str, market: str = "MS") -> list:
        matches = self.filter_matches(code, mode)

        if matches.empty:
            return []

        wanted_columns = [
            "MATCH_ID",
            "TARIH",
            "LIG",
            "EV_SAHIBI",
            "DEPLASMAN",
            "MS_RESULT",
            "KG_RESULT",
            "2_5_RESULT",
        ]

        existing_columns = [col for col in wanted_columns if col in matches.columns]
        if not existing_columns:
            return []

        export_df = matches[existing_columns].copy()
        return export_df.to_dict(orient="records")

    # --------------------------------------------------
    # AKILLI YORUM
    # --------------------------------------------------
    def generate_commentary(self, analysis: dict) -> list[str]:
        comments = []

        ms = analysis.get("MS", {})
        if ms:
            home = float(ms.get("1", 0))
            draw = float(ms.get("X", 0))
            away = float(ms.get("2", 0))

            if home >= 60:
                comments.append("Ev sahibi tarafı önde görünüyor.")
            elif away >= 60:
                comments.append("Deplasman tarafı önde görünüyor.")
            elif draw >= 40:
                comments.append("Beraberlik ihtimali göz ardı edilmemeli.")
            else:
                comments.append("Maç sonucu tarafında net bir üstünlük görünmüyor.")

        dc = analysis.get("DC", {})
        if dc:
            one_x = float(dc.get("1X", 0)) + float(dc.get("1X_1&2", 0))
            x_two = float(dc.get("X2", 0)) + float(dc.get("1&2_X2", 0))
            one_two = float(dc.get("1&2", 0)) + float(dc.get("1X_1&2", 0))

            best_dc = max(one_x, x_two, one_two)

            if best_dc >= 60:
                if best_dc == one_x:
                    comments.append("Çifte şans tarafında 1X daha güvenli görünüyor.")
                elif best_dc == x_two:
                    comments.append("Çifte şans tarafında X2 daha güvenli görünüyor.")
                else:
                    comments.append("Beraberliksiz senaryo daha güçlü görünüyor.")

        over25 = analysis.get("2_5", {})
        if over25:
            ust = float(over25.get("UST", 0))
            alt = float(over25.get("ALT", 0))

            if ust >= 60:
                comments.append("Gollü maç beklentisi öne çıkıyor.")
            elif alt >= 60:
                comments.append("Düşük skorlu maç beklentisi öne çıkıyor.")
            else:
                comments.append("2.5 gol marketinde dengeli bir görünüm var.")

        over15 = analysis.get("1_5", {})
        if over15:
            ust = float(over15.get("UST", 0))
            alt = float(over15.get("ALT", 0))

            if ust >= 70:
                comments.append("Maçta en az 2 gol çıkma ihtimali yüksek.")
            elif alt >= 60:
                comments.append("1.5 gol altı senaryosu sürpriz olmaz.")

        over05 = analysis.get("0_5", {})
        if over05:
            ust = float(over05.get("UST", 0))
            alt = float(over05.get("ALT", 0))

            if ust >= 80:
                comments.append("Maçta gol çıkma ihtimali çok yüksek.")
            elif alt >= 40:
                comments.append("Gol çıkmama ihtimali tamamen dışlanmamalı.")

        over35 = analysis.get("3_5", {})
        if over35:
            ust = float(over35.get("UST", 0))
            alt = float(over35.get("ALT", 0))

            if ust >= 60:
                comments.append("Yüksek skorlu maç ihtimali dikkat çekiyor.")
            elif alt >= 60:
                comments.append("4 gol ve üzeri senaryo zayıf görünüyor.")

        kg = analysis.get("KG", {})
        if kg:
            var_ = float(kg.get("VAR", 0))
            yok = float(kg.get("YOK", 0))

            if var_ >= 60:
                comments.append("Karşılıklı gol olasılığı yüksek.")
            elif yok >= 60:
                comments.append("Takımlardan birinin gol bulamama ihtimali güçlü.")

        iy = analysis.get("IY", {})
        if iy:
            iy1 = float(iy.get("1", 0))
            iyx = float(iy.get("X", 0))
            iy2 = float(iy.get("2", 0))

            if iy1 >= 45:
                comments.append("İlk yarıda ev sahibi tarafı öne çıkabilir.")
            elif iy2 >= 45:
                comments.append("İlk yarıda deplasman tarafı öne çıkabilir.")
            elif iyx >= 40:
                comments.append("İlk yarının dengeli geçme ihtimali var.")

        iyms = analysis.get("IY_MS", {})
        if iyms:
            best_key = None
            best_val = 0.0

            for key, value in iyms.items():
                val = float(value)
                if val > best_val:
                    best_val = val
                    best_key = key

            if best_key is not None and best_val >= 40:
                comments.append(f"İlk yarı / maç sonu tarafında {best_key} senaryosu öne çıkıyor.")

        unique_comments = []
        for comment in comments:
            if comment not in unique_comments:
                unique_comments.append(comment)

        if not unique_comments:
            unique_comments.append(
                "Bu kod için belirgin bir yorum üretilemedi, market dağılımları dengeli görünüyor."
            )

        return unique_comments

    # --------------------------------------------------
    # RESULT KOLONU BULMA
    # --------------------------------------------------
    def _find_result_column(self, selection_column: str) -> Optional[str]:
        """
        Örnek:
        MS_1 -> MS_RESULT
        KG_VAR -> KG_RESULT
        2_5_UST -> 2_5_RESULT
        EV_SAHIBI_1_5_ALT -> EV_SAHIBI_1_5_RESULT
        HND_02_1 -> HND_02_RESULT
        IY_MS_1_1 -> IY_MS_RESULT
        MAC_SKORU_2_1 -> MAC_SKORU_RESULT
        """
        selection_column = str(selection_column).strip().upper()
        parts = selection_column.split("_")

        for i in range(len(parts), 0, -1):
            prefix = "_".join(parts[:i])
            candidate = f"{prefix}_RESULT"

            if candidate in self.df.columns:
                return candidate

        return None

    # --------------------------------------------------
    # MARKET / SEÇİM KOLONU LİSTELERİ
    # --------------------------------------------------
    def get_available_odds_markets(self) -> list[str]:
        markets = set()

        for col in self.df.columns:
            if col.endswith("RESULT") or "_KOD" in col or col == "FULL_CODE":
                continue

            parts = col.split("_")
            if len(parts) < 2:
                continue

            for i in range(len(parts), 0, -1):
                prefix = "_".join(parts[:i])
                candidate = f"{prefix}_RESULT"
                if candidate in self.df.columns:
                    markets.add(prefix)
                    break

        return sorted(markets)

    def get_available_selection_columns(self) -> list[str]:
        columns = []

        for col in self.df.columns:
            if col.endswith("RESULT") or "_KOD" in col or col == "FULL_CODE":
                continue

            result_col = self._find_result_column(col)
            if result_col:
                columns.append(col)

        return sorted(columns)

    # --------------------------------------------------
    # GENEL MARKET ORAN ANALİZİ
    # --------------------------------------------------
    def analyze_odds(self, market: str, odd: float, tolerance: float = 0.0) -> dict:
        """
        Örn market='MS'
        MS_RESULT'a bağlı kolonları tarar: MS_1, MS_X, MS_2
        """
        df = self.df.copy()
        market = str(market).strip().upper()

        market_cols = []

        for col in df.columns:
            if col.endswith("RESULT") or "_KOD" in col or col == "FULL_CODE":
                continue

            result_col = self._find_result_column(col)
            if not result_col:
                continue

            if result_col == f"{market}_RESULT":
                market_cols.append(col)

        result_col = f"{market}_RESULT"

        if result_col not in df.columns:
            return {
                "market": market,
                "odd": odd,
                "tolerance": tolerance,
                "total_matches": 0,
                "analysis": {},
                "error": f"{result_col} kolonu bulunamadı"
            }

        results = {}
        total_matches = 0

        for col in market_cols:
            df[col] = pd.to_numeric(df[col], errors="coerce")

            if tolerance == 0:
                filtered = df[df[col].round(2) == round(odd, 2)]
            else:
                filtered = df[
                    (df[col] >= odd - tolerance) &
                    (df[col] <= odd + tolerance)
                ]

            total = len(filtered)

            if total == 0:
                continue

            value_counts = (
                filtered[result_col]
                .fillna("")
                .astype(str)
                .value_counts(normalize=True) * 100
            )

            results[col] = {
                "matches": total,
                "distribution": {
                    str(k): round(float(v), 2)
                    for k, v in value_counts.to_dict().items()
                    if str(k).strip() != ""
                }
            }

            total_matches += total

        return {
            "market": market,
            "odd": odd,
            "tolerance": tolerance,
            "total_matches": total_matches,
            "analysis": results
        }

    # --------------------------------------------------
    # TEK BAHİS KOLONU ORAN ANALİZİ
    # --------------------------------------------------
    def analyze_specific_odd_selection(
        self,
        selection_column: str,
        odd: float,
        tolerance: float = 0.0
    ) -> dict:
        """
        Kullanıcı direkt seçim kolonu seçer.
        Örn:
        MS_1 -> sonucu MS_RESULT'tan okur
        """
        df = self.df.copy()
        selection_column = str(selection_column).strip().upper()

        if selection_column not in df.columns:
            return {
                "error": f"{selection_column} kolonu bulunamadı",
                "selection_column": selection_column,
                "analysis": {},
                "matches": []
            }

        result_column = self._find_result_column(selection_column)

        if not result_column:
            return {
                "error": f"{selection_column} için RESULT kolonu bulunamadı",
                "selection_column": selection_column,
                "analysis": {},
                "matches": []
            }

        df[selection_column] = pd.to_numeric(df[selection_column], errors="coerce")

        if tolerance == 0:
            filtered = df[df[selection_column].round(2) == round(odd, 2)].copy()
        else:
            filtered = df[
                (df[selection_column] >= odd - tolerance) &
                (df[selection_column] <= odd + tolerance)
            ].copy()

        if filtered.empty:
            return {
                "selection_column": selection_column,
                "result_column": result_column,
                "odd": odd,
                "tolerance": tolerance,
                "total_matches": 0,
                "analysis": {},
                "matches": []
            }

        value_counts = (
            filtered[result_column]
            .fillna("")
            .astype(str)
            .value_counts(normalize=True) * 100
        )

        analysis = {
            str(k): round(float(v), 2)
            for k, v in value_counts.to_dict().items()
            if str(k).strip() != ""
        }

        wanted_columns = [
            "MATCH_ID",
            "TARIH",
            "LIG",
            "EV_SAHIBI",
            "DEPLASMAN",
            selection_column,
            result_column,
        ]

        existing_columns = [col for col in wanted_columns if col in filtered.columns]
        match_list = filtered[existing_columns].to_dict(orient="records")

        return {
            "selection_column": selection_column,
            "result_column": result_column,
            "odd": odd,
            "tolerance": tolerance,
            "total_matches": len(filtered),
            "analysis": analysis,
            "matches": match_list
        }

    # --------------------------------------------------
    # TAKIM ANALİZİ
    # --------------------------------------------------
    def get_available_teams(self) -> list[str]:
        teams = set()

        if "EV_SAHIBI" in self.df.columns:
            teams.update(
                self.df["EV_SAHIBI"]
                .fillna("")
                .astype(str)
                .str.strip()
                .tolist()
            )

        if "DEPLASMAN" in self.df.columns:
            teams.update(
                self.df["DEPLASMAN"]
                .fillna("")
                .astype(str)
                .str.strip()
                .tolist()
            )

        teams = {team for team in teams if team}
        return sorted(teams)

    def analyze_team(self, team: str, side: str) -> dict:
        team = str(team).strip()
        side = str(side).strip().lower()

        if side == "home":
            if "EV_SAHIBI" not in self.df.columns:
                return {
                    "team": team,
                    "side": side,
                    "total_matches": 0,
                    "matches": [],
                    "error": "EV_SAHIBI kolonu bulunamadı"
                }

            filtered = self.df[
                self.df["EV_SAHIBI"]
                .fillna("")
                .astype(str)
                .str.strip()
                .str.lower() == team.lower()
            ].copy()

        elif side == "away":
            if "DEPLASMAN" not in self.df.columns:
                return {
                    "team": team,
                    "side": side,
                    "total_matches": 0,
                    "matches": [],
                    "error": "DEPLASMAN kolonu bulunamadı"
                }

            filtered = self.df[
                self.df["DEPLASMAN"]
                .fillna("")
                .astype(str)
                .str.strip()
                .str.lower() == team.lower()
            ].copy()

        else:
            return {
                "team": team,
                "side": side,
                "total_matches": 0,
                "matches": [],
                "error": "Geçersiz side değeri. home veya away olmalı."
            }

        wanted_columns = [
            "MATCH_ID",
            "TARIH",
            "LIG",
            "EV_SAHIBI",
            "DEPLASMAN",
            "MS_RESULT",
            "KG_RESULT",
            "2_5_RESULT",
        ]

        existing_columns = [col for col in wanted_columns if col in filtered.columns]

        return {
            "team": team,
            "side": side,
            "total_matches": len(filtered),
            "matches": filtered[existing_columns].to_dict(orient="records"),
        }