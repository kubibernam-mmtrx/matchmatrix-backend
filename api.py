from fastapi import FastAPI
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware

from ultimate_analyzer import UltimateAnalyzer

app = FastAPI(title="MatchMatrix Analyzer API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

engine = UltimateAnalyzer()


class AnalyzeRequest(BaseModel):
    code: str
    mode: str


class OddsRequest(BaseModel):
    market: str
    odd: float
    tolerance: float = 0.0


class SpecificOddRequest(BaseModel):
    selection_column: str
    odd: float
    tolerance: float = 0.0


class TeamAnalysisRequest(BaseModel):
    team: str
    side: str  # home | away


@app.get("/")
def root():
    return {"message": "MatchMatrix API aktif"}


@app.get("/available-markets")
def available_markets():
    return {
        "markets": engine.get_available_odds_markets()
    }


@app.get("/available-selection-columns")
def available_selection_columns():
    return {
        "selection_columns": engine.get_available_selection_columns()
    }


@app.get("/available-teams")
def available_teams():
    return {
        "teams": engine.get_available_teams()
    }


@app.post("/analyze")
def analyze(req: AnalyzeRequest):
    analysis = engine.analyze(req.code, req.mode)
    commentary = engine.generate_commentary(analysis)
    matches = engine.list_matches(req.code, req.mode, "MS")

    return {
        "code": req.code,
        "mode": req.mode,
        "analysis": analysis,
        "commentary": commentary,
        "matches": matches,
    }


@app.post("/odds-analysis")
def odds_analysis(req: OddsRequest):
    return engine.analyze_odds(
        market=req.market,
        odd=req.odd,
        tolerance=req.tolerance,
    )


@app.post("/specific-odds-analysis")
def specific_odds_analysis(req: SpecificOddRequest):
    return engine.analyze_specific_odd_selection(
        selection_column=req.selection_column,
        odd=req.odd,
        tolerance=req.tolerance,
    )


@app.post("/team-analysis")
def team_analysis(req: TeamAnalysisRequest):
    return engine.analyze_team(
        team=req.team,
        side=req.side,
    )