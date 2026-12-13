import pandas as pd

from engine.confluence import ConfluenceEngine


def test_confluence_returns_market_bias_and_strength_series():
    df = pd.DataFrame({
        "high": [101.0, 102.0],
        "low": [99.0, 100.0],
        "close": [100.0, 101.0],
        "bos": ["Bullish BOS", "Bullish BOS"],
        "choch": ["Bullish CHoCH", "Bullish CHoCH"],
        "discount_zone": [True, True],
    })
    result = ConfluenceEngine().detect(df)
    assert result["market_bias"].tolist() == ["Bullish", "Bullish"]
    assert result["signal_strength"].iloc[-1] in {"Medium", "Strong", "Very Strong", "Weak"}
    assert result["signal_strength"].notna().all()


def test_confluence_neutral_score_has_weak_strength():
    df = pd.DataFrame({"high": [10.0], "low": [8.0], "close": [9.0]})
    result = ConfluenceEngine().detect(df)
    assert result["market_bias"].iloc[0] == "Neutral"
    assert result["signal_strength"].iloc[0] == "Weak"
