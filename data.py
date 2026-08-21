"""株価データの取得とテクニカル指標の計算をまとめたモジュール。"""

import pandas as pd
import yfinance as yf
import streamlit as st

from config import (
    BADGE_THRESHOLD,
    BB_NUM_STD,
    BB_PERIOD,
    HISTORY_PERIOD,
    MACD_FAST,
    MACD_SIGNAL,
    MACD_SLOW,
    RSI_OVERBOUGHT,
    RSI_OVERSOLD,
    RSI_PERIOD,
    SMA_LONG,
    SMA_SHORT,
    SR_LOOKBACK,
    SR_PROXIMITY_PCT,
    STOCH_D_SMOOTH,
    STOCH_K_SMOOTH,
    STOCH_OVERBOUGHT,
    STOCH_OVERSOLD,
    STOCH_PERIOD,
    TREND_LOOKBACK,
    TREND_THRESHOLD_PCT,
    VOLUME_MA_PERIOD,
    VOLUME_SPIKE_RATIO,
)


def to_yf_symbol(code: str) -> str:
    """東証コードを yfinance 用のシンボルに変換する。"""
    return f"{code}.T"


@st.cache_data(ttl=60 * 30, show_spinner=False)
def fetch_history(code: str) -> pd.DataFrame:
    """指定コードの株価履歴を取得する(30分キャッシュ)。"""
    symbol = to_yf_symbol(code)
    df = yf.Ticker(symbol).history(period=HISTORY_PERIOD, auto_adjust=False)
    return df


def calc_rsi(close: pd.Series, period: int = RSI_PERIOD) -> pd.Series:
    """RSI(相対力指数)を計算する。"""
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()

    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    rsi = rsi.where(avg_loss != 0, 100)  # 下落がゼロなら RSI=100
    return rsi


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """移動平均・RSI・MACD・ボリンジャーバンド・出来高平均・ストキャスティクスの列を追加する。"""
    out = df.copy()

    # 移動平均線
    out["SMA_SHORT"] = out["Close"].rolling(SMA_SHORT).mean()
    out["SMA_LONG"] = out["Close"].rolling(SMA_LONG).mean()

    # RSI
    out["RSI"] = calc_rsi(out["Close"])

    # MACD
    ema_fast = out["Close"].ewm(span=MACD_FAST, adjust=False).mean()
    ema_slow = out["Close"].ewm(span=MACD_SLOW, adjust=False).mean()
    out["MACD"] = ema_fast - ema_slow
    out["MACD_SIGNAL"] = out["MACD"].ewm(span=MACD_SIGNAL, adjust=False).mean()
    out["MACD_HIST"] = out["MACD"] - out["MACD_SIGNAL"]

    # ボリンジャーバンド
    bb_mid = out["Close"].rolling(BB_PERIOD).mean()
    bb_std = out["Close"].rolling(BB_PERIOD).std()
    out["BB_MID"] = bb_mid
    out["BB_UPPER"] = bb_mid + BB_NUM_STD * bb_std
    out["BB_LOWER"] = bb_mid - BB_NUM_STD * bb_std

    # 出来高の平均(急増判定に使用)
    out["VOL_MA"] = out["Volume"].rolling(VOLUME_MA_PERIOD).mean()

    # ストキャスティクス(スロー型: %Kを平滑化し、その移動平均を%Dとする)
    low_n = out["Low"].rolling(STOCH_PERIOD).min()
    high_n = out["High"].rolling(STOCH_PERIOD).max()
    raw_k = (out["Close"] - low_n) / (high_n - low_n) * 100
    out["STOCH_K"] = raw_k.rolling(STOCH_K_SMOOTH).mean()
    out["STOCH_D"] = out["STOCH_K"].rolling(STOCH_D_SMOOTH).mean()

    return out


def _line_state(fast: pd.Series, slow: pd.Series) -> str:
    """2本の線(fastとslow)の関係を返す。cross_up/cross_down/above/below/unknown。"""
    valid = pd.concat([fast, slow], axis=1).dropna()
    if len(valid) < 2:
        return "unknown"

    f_prev, s_prev = valid.iloc[-2]
    f_last, s_last = valid.iloc[-1]

    if f_prev <= s_prev and f_last > s_last:
        return "cross_up"
    if f_prev >= s_prev and f_last < s_last:
        return "cross_down"
    if f_last > s_last:
        return "above"
    return "below"


def judge_cross(df: pd.DataFrame) -> str:
    """直近の移動平均線の状態からゴールデンクロス/デッドクロスを判定する。"""
    state = _line_state(df["SMA_SHORT"], df["SMA_LONG"])
    return {
        "cross_up": "ゴールデンクロス(直近)",
        "cross_down": "デッドクロス(直近)",
        "above": "短期線が上(上昇基調)",
        "below": "短期線が下(下降基調)",
        "unknown": "判定不可",
    }[state]


BADGE_BUY = {"level": "buy", "label": "買い時に近い", "icon": "🟢"}
BADGE_WATCH = {"level": "watch", "label": "様子見", "icon": "🟡"}
BADGE_SELL = {"level": "sell", "label": "売り時に近い", "icon": "🔴"}
BADGE_ERROR = {"level": "error", "label": "データ取得失敗", "icon": "⚪"}


def _vote_ma(cross_state: str) -> tuple[int, str]:
    if cross_state == "ゴールデンクロス(直近)":
        return 1, f"短期MA({SMA_SHORT}日)が長期MA({SMA_LONG}日)を直近で上に抜けました(ゴールデンクロス)"
    if cross_state == "デッドクロス(直近)":
        return -1, f"短期MA({SMA_SHORT}日)が長期MA({SMA_LONG}日)を直近で下に抜けました(デッドクロス)"
    if cross_state == "短期線が上(上昇基調)":
        return 1, f"短期MA({SMA_SHORT}日)が長期MA({SMA_LONG}日)より上にあり、上昇基調が続いています"
    if cross_state == "短期線が下(下降基調)":
        return -1, f"短期MA({SMA_SHORT}日)が長期MA({SMA_LONG}日)より下にあり、下降基調が続いています"
    return 0, "移動平均線を判定できるデータが不足しています"


def _vote_rsi(rsi: float) -> tuple[int, str]:
    if rsi is None or pd.isna(rsi):
        return 0, "RSIを計算できるデータが不足しています"
    if rsi <= RSI_OVERSOLD:
        return 1, f"RSIが{rsi:.1f}で、売られすぎの目安({RSI_OVERSOLD}以下)に入っています"
    if rsi >= RSI_OVERBOUGHT:
        return -1, f"RSIが{rsi:.1f}で、買われすぎの目安({RSI_OVERBOUGHT}以上)に入っています"
    return 0, f"RSIは{rsi:.1f}で中立圏です"


def _vote_macd(df: pd.DataFrame) -> tuple[int, str]:
    state = _line_state(df["MACD"], df["MACD_SIGNAL"])
    if state == "cross_up":
        return 1, "MACDがシグナルラインを直近で上に抜けました(上昇の勢いが強まっています)"
    if state == "cross_down":
        return -1, "MACDがシグナルラインを直近で下に抜けました(下落の勢いが強まっています)"
    if state == "above":
        return 1, "MACDがシグナルラインより上にあり、上昇の勢いが続いています"
    if state == "below":
        return -1, "MACDがシグナルラインより下にあり、下落の勢いが続いています"
    return 0, "MACDを判定できるデータが不足しています"


def _vote_bb(close: float, lower: float, upper: float, mid: float) -> tuple[int, str]:
    if pd.isna(lower) or pd.isna(upper) or pd.isna(mid):
        return 0, "ボリンジャーバンドを計算できるデータが不足しています"
    if close <= lower:
        return 1, f"終値がボリンジャーバンド下限({lower:,.0f}円)まで下落しており、下がりすぎの可能性があります"
    if close >= upper:
        return -1, f"終値がボリンジャーバンド上限({upper:,.0f}円)まで上昇しており、上がりすぎの可能性があります"
    return 0, f"終値はボリンジャーバンドの中間({mid:,.0f}円)付近で推移しています"


def _vote_volume(volume: float, vol_avg: float, price_change: float) -> tuple[int, str]:
    if pd.isna(vol_avg) or vol_avg == 0 or pd.isna(volume):
        return 0, "出来高を判定できるデータが不足しています"

    ratio = volume / vol_avg
    if ratio < VOLUME_SPIKE_RATIO:
        return 0, f"出来高は普段の{ratio:.1f}倍で、目立った急増はありません"

    if price_change is not None and price_change > 0:
        return 1, f"出来高が普段の{ratio:.1f}倍に急増し、株価も上昇しています(強い買いの動きの可能性)"
    if price_change is not None and price_change < 0:
        return -1, f"出来高が普段の{ratio:.1f}倍に急増し、株価が下落しています(強い売りの動きの可能性)"
    return 0, f"出来高が普段の{ratio:.1f}倍に急増していますが、値動きは小さめです"


def _vote_stoch(k: float, d: float) -> tuple[int, str]:
    if pd.isna(d):
        return 0, "ストキャスティクスを計算できるデータが不足しています"
    if d <= STOCH_OVERSOLD:
        return 1, f"ストキャスティクス(%D={d:.1f})が{STOCH_OVERSOLD}以下で、売られすぎ水準です"
    if d >= STOCH_OVERBOUGHT:
        return -1, f"ストキャスティクス(%D={d:.1f})が{STOCH_OVERBOUGHT}以上で、買われすぎ水準です"
    return 0, f"ストキャスティクス(%D={d:.1f})は中立圏です"


def _vote_support_resistance(df: pd.DataFrame) -> tuple[int, str]:
    """直近安値(サポートライン)・直近高値(レジスタンスライン)と現在値の位置関係を判定する。"""
    window = df.iloc[:-1].tail(SR_LOOKBACK)  # 当日を除く直近N日
    if len(window) < SR_LOOKBACK // 2:
        return 0, "支持線・抵抗線を判定できるデータが不足しています"

    resistance = window["High"].max()
    support = window["Low"].min()
    close = df["Close"].iloc[-1]

    if pd.isna(resistance) or pd.isna(support) or resistance <= support:
        return 0, "支持線・抵抗線を判定できるデータが不足しています"

    if close > resistance:
        return 1, f"直近{SR_LOOKBACK}日の高値(レジスタンスライン、{resistance:,.0f}円)を上に突破しました(上昇のブレイクの可能性)"
    if close < support:
        return -1, f"直近{SR_LOOKBACK}日の安値(サポートライン、{support:,.0f}円)を下に割り込みました(下落のブレイクの可能性)"

    if (resistance - close) / resistance <= SR_PROXIMITY_PCT:
        return -1, f"レジスタンスライン(直近高値、{resistance:,.0f}円)に接近しています(跳ね返される可能性)"
    if (close - support) / support <= SR_PROXIMITY_PCT:
        return 1, f"サポートライン(直近安値、{support:,.0f}円)に接近しています(反発する可能性)"

    return 0, f"直近のレンジ(安値{support:,.0f}円〜高値{resistance:,.0f}円)の中間付近で推移しています"


def _vote_trend(df: pd.DataFrame) -> tuple[int, str]:
    """長期MAの傾きから、大まかなトレンド(上昇/下降/横ばい)を判定する。"""
    valid = df["SMA_LONG"].dropna()
    if len(valid) < TREND_LOOKBACK + 1:
        return 0, "トレンドを判定できるデータが不足しています"

    today = valid.iloc[-1]
    past = valid.iloc[-1 - TREND_LOOKBACK]
    if pd.isna(past) or past == 0:
        return 0, "トレンドを判定できるデータが不足しています"

    change_pct = (today - past) / past * 100

    if change_pct >= TREND_THRESHOLD_PCT:
        return 1, f"長期MAが{TREND_LOOKBACK}日前より{change_pct:.1f}%上昇しており、大きな流れは上昇トレンドです"
    if change_pct <= -TREND_THRESHOLD_PCT:
        return -1, f"長期MAが{TREND_LOOKBACK}日前より{abs(change_pct):.1f}%下降しており、大きな流れは下降トレンドです"
    return 0, f"長期MAはほぼ横ばい({change_pct:+.1f}%)で、はっきりしたトレンドは見られません"


def _candle_body(row) -> float:
    return abs(row["Close"] - row["Open"])


def _is_bullish_engulfing(prev, last) -> bool:
    return (
        prev["Close"] < prev["Open"]
        and last["Close"] > last["Open"]
        and last["Open"] <= prev["Close"]
        and last["Close"] >= prev["Open"]
    )


def _is_bearish_engulfing(prev, last) -> bool:
    return (
        prev["Close"] > prev["Open"]
        and last["Close"] < last["Open"]
        and last["Open"] >= prev["Close"]
        and last["Close"] <= prev["Open"]
    )


def _is_hammer(row) -> bool:
    body = _candle_body(row)
    if body == 0:
        return False
    lower_shadow = min(row["Close"], row["Open"]) - row["Low"]
    upper_shadow = row["High"] - max(row["Close"], row["Open"])
    return lower_shadow >= 2 * body and upper_shadow <= body * 0.5


def _is_shooting_star(row) -> bool:
    body = _candle_body(row)
    if body == 0:
        return False
    upper_shadow = row["High"] - max(row["Close"], row["Open"])
    lower_shadow = min(row["Close"], row["Open"]) - row["Low"]
    return upper_shadow >= 2 * body and lower_shadow <= body * 0.5


def _vote_candle(df: pd.DataFrame) -> tuple[int, str]:
    """直近のローソク足の形から、反発/反落のサインを探す。"""
    if len(df) < 6:
        return 0, "ローソク足のパターンを判定できるデータが不足しています"

    last = df.iloc[-1]
    prev = df.iloc[-2]
    five_day_change = df["Close"].iloc[-1] - df["Close"].iloc[-6]

    if _is_bullish_engulfing(prev, last):
        return 1, "前日の陰線を今日の陽線が包み込む「陽の包み足」が出現しました(反発のサインの可能性)"
    if _is_bearish_engulfing(prev, last):
        return -1, "前日の陽線を今日の陰線が包み込む「陰の包み足」が出現しました(反落のサインの可能性)"
    if _is_hammer(last) and five_day_change < 0:
        return 1, "下落が続いた後、下ヒゲの長い「ハンマー」が出現しました(反発のサインの可能性)"
    if _is_shooting_star(last) and five_day_change > 0:
        return -1, "上昇が続いた後、上ヒゲの長い「流れ星」が出現しました(反落のサインの可能性)"
    return 0, "目立った反転のローソク足パターンは見られません"


def evaluate_stock(df: pd.DataFrame) -> dict:
    """9つのテクニカル指標・チャート分析を「買い/売り/中立」の投票として集計し、判定バッジを作る。

    指標(それぞれ 買い+1 / 売り-1 / 中立0 の1票):
      1. 移動平均線(ゴールデンクロス/デッドクロス・トレンド)
      2. RSI(売られすぎ/買われすぎ)
      3. MACD(シグナルラインとの位置関係)
      4. ボリンジャーバンド(上限/下限からの位置)
      5. 出来高(平均の何倍に急増しているか、値動きの方向とあわせて判定)
      6. ストキャスティクス(%Dの売られすぎ/買われすぎ)
      7. 支持線・抵抗線(直近の安値・高値との位置関係、上抜け/下抜け)
      8. 大きなトレンド(長期MAの傾きによる上昇/下降/横ばいの判定)
      9. ローソク足の形(包み足・ハンマー・流れ星などの反転サイン)

    合計スコアが +BADGE_THRESHOLD 以上 → 「買い時に近い」
    合計スコアが -BADGE_THRESHOLD 以下 → 「売り時に近い」
    それ以外 → 「様子見」
    """
    last = df.iloc[-1]
    prev_close = df["Close"].iloc[-2] if len(df) >= 2 else None
    price_change = (last["Close"] - prev_close) if prev_close is not None else None

    cross_state = judge_cross(df)

    indicators = [
        ("移動平均線", *_vote_ma(cross_state)),
        ("RSI", *_vote_rsi(last.get("RSI"))),
        ("MACD", *_vote_macd(df)),
        ("ボリンジャーバンド", *_vote_bb(last["Close"], last.get("BB_LOWER"), last.get("BB_UPPER"), last.get("BB_MID"))),
        ("出来高", *_vote_volume(last.get("Volume"), last.get("VOL_MA"), price_change)),
        ("ストキャスティクス", *_vote_stoch(last.get("STOCH_K"), last.get("STOCH_D"))),
        ("支持線・抵抗線", *_vote_support_resistance(df)),
        ("大きなトレンド", *_vote_trend(df)),
        ("ローソク足の形", *_vote_candle(df)),
    ]

    score = sum(vote for _, vote, _ in indicators)
    buy_votes = sum(1 for _, vote, _ in indicators if vote > 0)
    sell_votes = sum(1 for _, vote, _ in indicators if vote < 0)

    reasons = [
        {
            "indicator": name,
            "direction": "buy" if vote > 0 else ("sell" if vote < 0 else "neutral"),
            "text": f"【{name}】{text}",
        }
        for name, vote, text in indicators
    ]

    if score >= BADGE_THRESHOLD:
        badge = BADGE_BUY
    elif score <= -BADGE_THRESHOLD:
        badge = BADGE_SELL
    else:
        badge = BADGE_WATCH

    return {
        **badge,
        "score": score,
        "buy_votes": buy_votes,
        "sell_votes": sell_votes,
        "total_indicators": len(indicators),
        "reasons": reasons,
    }


def build_summary_row(item: dict) -> dict:
    """1銘柄分のサマリー行(一覧テーブル用)を作る。"""
    code = item["code"]
    raw = fetch_history(code)

    if raw is None or raw.empty:
        eval_result = {
            **BADGE_ERROR,
            "score": 0,
            "buy_votes": 0,
            "sell_votes": 0,
            "total_indicators": 0,
            "reasons": [
                {"indicator": "-", "direction": "neutral", "text": "株価データを取得できませんでした(証券コードをご確認ください)"},
            ],
        }
        return {
            "会社名": item["name"],
            "入力名": item["input_name"],
            "コード": code,
            "現在値": None,
            "前日比％": None,
            "短期MA": None,
            "長期MA": None,
            "クロス状態": "データ取得失敗",
            "RSI": None,
            "サイン": eval_result["label"],
            "備考": item.get("note", ""),
            "eval": eval_result,
        }

    df = add_indicators(raw)
    last = df.iloc[-1]
    prev_close = df["Close"].iloc[-2] if len(df) >= 2 else None
    change_pct = (
        (last["Close"] - prev_close) / prev_close * 100
        if prev_close not in (None, 0)
        else None
    )

    cross_state = judge_cross(df)
    rsi_value = last["RSI"] if "RSI" in df else None
    eval_result = evaluate_stock(df)

    return {
        "会社名": item["name"],
        "入力名": item["input_name"],
        "コード": code,
        "現在値": round(float(last["Close"]), 1),
        "前日比％": round(float(change_pct), 2) if change_pct is not None else None,
        "短期MA": round(float(last["SMA_SHORT"]), 1) if pd.notna(last["SMA_SHORT"]) else None,
        "長期MA": round(float(last["SMA_LONG"]), 1) if pd.notna(last["SMA_LONG"]) else None,
        "クロス状態": cross_state,
        "RSI": round(float(rsi_value), 1) if pd.notna(rsi_value) else None,
        "サイン": eval_result["label"],
        "備考": item.get("note", ""),
        "eval": eval_result,
    }
