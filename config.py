# 監視銘柄リスト
# コードは東京証券取引所の証券コード。yfinance では末尾に ".T" を付けて指定する。
#
# 「太陽電光」という社名は東証に見つからなかったため、
# 半導体関連の電子部品メーカーとして最も近い「太陽誘電(6976)」を暫定的に採用しています。
# もし別の会社(例: 太陽ホールディングス 4626 など)を意図している場合は、
# 下記 WATCHLIST のコードを書き換えてください。
WATCHLIST = [
    {"name": "SCREENホールディングス", "input_name": "スクリーン", "code": "7735"},
    {"name": "信越化学工業", "input_name": "信越化学", "code": "4063"},
    {"name": "野村マイクロ・サイエンス", "input_name": "野村マイクロ", "code": "6254"},
    {"name": "IHI", "input_name": "IHI", "code": "7013"},
    {"name": "ファナック", "input_name": "ファナック", "code": "6954"},
    {"name": "日東紡績", "input_name": "日東紡績", "code": "3110"},
    {
        "name": "太陽誘電",
        "input_name": "太陽電光",
        "code": "6976",
        "note": "「太陽電光」は東証に該当なし。電子部品大手「太陽誘電」を暫定採用(要確認)",
    },
    {"name": "ディスコ", "input_name": "ディスコ", "code": "6146"},
    {"name": "東京エレクトロン", "input_name": "東京エレクトロン", "code": "8035"},
    {
        "name": "キオクシアホールディングス",
        "input_name": "キオクシア",
        "code": "285A",
        "note": "2024年12月上場。新方式の英数字コード(末尾Tなし)",
    },
    {"name": "TOWA", "input_name": "TOWA", "code": "6315"},
    {"name": "ローム", "input_name": "ローム", "code": "6963"},
    {"name": "レーザーテック", "input_name": "レーザーテック", "code": "6920"},
    {"name": "味の素", "input_name": "味の素", "code": "2802"},
    {"name": "SUMCO", "input_name": "SUMCO", "code": "3436"},
    {"name": "HOYA", "input_name": "HOYA", "code": "7741"},
]

# テクニカル指標のパラメータ(日本株でよく使われる一般的な設定)
SMA_SHORT = 25   # 短期移動平均(日)
SMA_LONG = 75    # 長期移動平均(日)
RSI_PERIOD = 14  # RSI期間(日)
RSI_OVERSOLD = 30   # 売られすぎ目安
RSI_OVERBOUGHT = 70  # 買われすぎ目安

MACD_FAST = 12    # MACD 短期EMA(日)
MACD_SLOW = 26    # MACD 長期EMA(日)
MACD_SIGNAL = 9   # MACDシグナル線(日)

BB_PERIOD = 20    # ボリンジャーバンドの期間(日)
BB_NUM_STD = 2     # ボリンジャーバンドの標準偏差の倍率

VOLUME_MA_PERIOD = 20        # 出来高の平均を取る期間(日)
VOLUME_SPIKE_RATIO = 2.0     # この倍率以上を「出来高急増」とみなす

STOCH_PERIOD = 14   # ストキャスティクスの期間(日)
STOCH_K_SMOOTH = 3  # %Kの平滑化(日)
STOCH_D_SMOOTH = 3  # %Dの平滑化(日)
STOCH_OVERSOLD = 20   # 売られすぎ目安
STOCH_OVERBOUGHT = 80  # 買われすぎ目安

# 支持線(サポートライン)・抵抗線(レジスタンスライン)
SR_LOOKBACK = 60          # 直近何日の高値・安値からラインを引くか
SR_PROXIMITY_PCT = 0.03   # ラインからこの割合(3%)以内なら「接近」とみなす

# 大まかなトレンド判定(長期MAの傾きで判断)
TREND_LOOKBACK = 20        # 何日前の長期MAと比較するか
TREND_THRESHOLD_PCT = 3.0  # この%以上動いていればトレンドあり、それ未満は横ばい

# 判定バッジのしきい値: 9指標の投票(買い+1/売り-1/中立0)の合計スコアで判定
# 合計が +BADGE_THRESHOLD 以上で「買い時に近い」、-BADGE_THRESHOLD 以下で「売り時に近い」
BADGE_THRESHOLD = 4

# 株価取得期間(移動平均・RSI・MACD等の計算に必要な分を確保するため長めに取得)
HISTORY_PERIOD = "1y"
