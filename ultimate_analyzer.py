import os
from typing import Optional

import pandas as pd


class UltimateAnalyzer:
    def __init__(self, excel_path: str = "Analiz.xlsx"):
        if not os.path.isabs(excel_path):
            base_dir = os.path.dirname(os.path.abspath(__file__))
            excel_path = os.path.join(base_dir, excel_path)

        self.df = pd.read_excel(excel_path)

        self.df.columns = (
            self.df.columns
            .astype(str)
            .str.strip()
            .str.replace(" ", "_", regex=False)
            .str.upper()
        )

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

        full_code = (
            self.df[self.code_cols]
            .fillna("")
            .astype(str)
            .agg("".join, axis=1)
            .str.strip()
        )

        self.df = self.df.copy()
        self.df["FULL_CODE"] = full_code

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
            "0_5_RESULT",
            "1_5_RESULT",
            "2_5_RESULT",
            "3_5_RESULT",
            "IY_RESULT",
            "IY_MS_RESULT",
            "DC_RESULT",
        ]

        existing_columns = [col for col in wanted_columns if col in matches.columns]
        if not existing_columns:
            return []

        return matches[existing_columns].to_dict(orient="records")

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

        over25 = analysis.get("2_5", {})
        if over25:
            ust = float(over25.get("UST", 0))
            alt = float(over25.get("ALT", 0))

            if ust >= 60:
                comments.append("Gollü maç beklentisi öne çıkıyor.")
            elif alt >= 60:
                comments.append("Düşük skorlu maç beklentisi öne çıkıyor.")

        kg = analysis.get("KG", {})
        if kg:
            var_ = float(kg.get("VAR", 0))
            yok = float(kg.get("YOK", 0))

            if var_ >= 60:
                comments.append("Karşılıklı gol olasılığı yüksek.")
            elif yok >= 60:
                comments.append("Takımlardan birinin gol bulamama ihtimali güçlü.")

        unique_comments = []
        for comment in comments:
            if comment not in unique_comments:
                unique_comments.append(comment)

        if not unique_comments:
            unique_comments.append(
                "Bu analiz için belirgin bir yorum üretilemedi, market dağılımları dengeli görünüyor."
            )

        return unique_comments

    # --------------------------------------------------
    # RESULT KOLONU BUL
    # --------------------------------------------------
    def _find_result_column(self, selection_column: str) -> Optional[str]:
        selection_column = str(selection_column).strip().upper()
        parts = selection_column.split("_")

        for i in range(len(parts), 0, -1):
            prefix = "_".join(parts[:i])
            candidate = f"{prefix}_RESULT"
            if candidate in self.df.columns:
                return candidate

        return None

    # --------------------------------------------------
    # ORAN ANALİZİ İÇİN LİSTELER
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
                "matches": [],
                "error": f"{result_col} kolonu bulunamadı"
            }

        results = {}
        total_matches = 0
        collected_matches = []

        for col in market_cols:
            df[col] = pd.to_numeric(df[col], errors="coerce")

            if tolerance == 0:
                filtered = df[df[col].round(2) == round(odd, 2)].copy()
            else:
                filtered = df[
                    (df[col] >= odd - tolerance) &
                    (df[col] <= odd + tolerance)
                ].copy()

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

            wanted_columns = [
                "MATCH_ID",
                "TARIH",
                "LIG",
                "EV_SAHIBI",
                "DEPLASMAN",
                col,
                "MS_RESULT",
                "KG_RESULT",
                "0_5_RESULT",
                "1_5_RESULT",
                "2_5_RESULT",
                "3_5_RESULT",
                "IY_RESULT",
                "IY_MS_RESULT",
                "DC_RESULT",
            ]
            existing_columns = [c for c in wanted_columns if c in filtered.columns]
            collected_matches.extend(filtered[existing_columns].to_dict(orient="records"))

            total_matches += total

        return {
            "market": market,
            "odd": odd,
            "tolerance": tolerance,
            "total_matches": total_matches,
            "analysis": results,
            "matches": collected_matches,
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
            "MS_RESULT",
            "KG_RESULT",
            "0_5_RESULT",
            "1_5_RESULT",
            "2_5_RESULT",
            "3_5_RESULT",
            "IY_RESULT",
            "IY_MS_RESULT",
            "DC_RESULT",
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
        team_lower = team.lower()

        if side == "home":
            if "EV_SAHIBI" not in self.df.columns:
                return {
                    "team": team,
                    "side": side,
                    "total_matches": 0,
                    "matches": [],
                    "analysis": {},
                    "error": "EV_SAHIBI kolonu bulunamadı"
                }

            filtered = self.df[
                self.df["EV_SAHIBI"]
                .fillna("")
                .astype(str)
                .str.strip()
                .str.lower()
                .str.contains(team_lower, na=False)
            ].copy()

        elif side == "away":
            if "DEPLASMAN" not in self.df.columns:
                return {
                    "team": team,
                    "side": side,
                    "total_matches": 0,
                    "matches": [],
                    "analysis": {},
                    "error": "DEPLASMAN kolonu bulunamadı"
                }

            filtered = self.df[
                self.df["DEPLASMAN"]
                .fillna("")
                .astype(str)
                .str.strip()
                .str.lower()
                .str.contains(team_lower, na=False)
            ].copy()

        else:
            return {
                "team": team,
                "side": side,
                "total_matches": 0,
                "matches": [],
                "analysis": {},
                "error": "Geçersiz side değeri. home veya away olmalı."
            }

        result_cols_for_team = [
            "MS_RESULT",
            "KG_RESULT",
            "0_5_RESULT",
            "1_5_RESULT",
            "2_5_RESULT",
            "3_5_RESULT",
            "IY_RESULT",
            "IY_MS_RESULT",
            "DC_RESULT",
        ]

        team_analysis = {}
        for col in result_cols_for_team:
            if col in filtered.columns:
                counts = (
                    filtered[col]
                    .fillna("")
                    .astype(str)
                    .value_counts(normalize=True) * 100
                )

                market_name = col.replace("_RESULT", "")
                team_analysis[market_name] = {
                    str(k): round(float(v), 2)
                    for k, v in counts.to_dict().items()
                    if str(k).strip() != ""
                }

        wanted_columns = [
            "MATCH_ID",
            "TARIH",
            "LIG",
            "EV_SAHIBI",
            "DEPLASMAN",
            "MS_RESULT",
            "KG_RESULT",
            "0_5_RESULT",
            "1_5_RESULT",
            "2_5_RESULT",
            "3_5_RESULT",
            "IY_RESULT",
            "IY_MS_RESULT",
            "DC_RESULT",
        ]

        existing_columns = [col for col in wanted_columns if col in filtered.columns]

        return {
            "team": team,
            "side": side,
            "total_matches": len(filtered),
            "analysis": team_analysis,
            "matches": filtered[existing_columns].to_dict(orient="records"),
        }