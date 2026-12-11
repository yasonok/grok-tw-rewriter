"""The Taiwan localisation tables.

Everything here is a small, readable table. Add a row when you hit a mainland
word that slips through; nothing else needs to change.

Two lists matter as much as the replacements themselves:

* ``PROTECTED_TERMS`` - names that must survive untouched.
* ``FILLERS`` - phrases that carry no information and can be dropped.
"""
from __future__ import annotations

# Mainland wording -> Taiwan wording. Longer entries are applied first, so
# "短視頻" wins over "視頻".
TERM_MAP: dict[str, str] = {
    "視頻通話": "視訊通話",
    "短視頻": "短影音",
    "直播帶貨": "直播銷售",
    "移動端": "行動裝置",
    "用戶端": "使用者端",
    "數據庫": "資料庫",
    "服務器": "伺服器",
    "文件夾": "資料夾",
    "寬帶": "寬頻",
    "短信": "簡訊",
    "出租車": "計程車",
    "公交車": "公車",
    "轉化率": "轉換率",
    "視頻": "影片",
    "質量": "品質",
    "信息": "資訊",
    "網絡": "網路",
    "軟件": "軟體",
    "硬件": "硬體",
    "屏幕": "螢幕",
    "鼠標": "滑鼠",
    "打印": "列印",
    "智能": "智慧",
    "博主": "創作者",
    "水平": "水準",
    "立馬": "馬上",
    "給力": "有力",
    "靠譜": "可靠",
    "接地氣": "生活化",
    "性價比": "CP 值",
    "顏值": "外型",
    "默認": "預設",
    "運營": "營運",
    "兼容": "相容",
    "卸載": "移除",
    "反饋": "回饋",
    "對標": "以⋯⋯為基準",
    "爆款": "熱銷款",
    "營銷": "行銷",
    "代碼": "程式碼",
    "地鐵": "捷運",
    "小區": "社區",
    "郵箱": "信箱",
}

# Names that must not be rewritten even though they contain mainland wording.
PROTECTED_TERMS: tuple[str, ...] = (
    "公眾號",
    "視頻號",
    "小紅書",
    "抖音",
    "微信",
    "淘寶",
    "支付寶",
    "快手",
)

# Phrases that only add noise. They are removed together with the punctuation
# that follows them.
FILLERS: tuple[str, ...] = (
    "總的來說",
    "綜上所述",
    "眾所周知",
    "不可忽視的是",
    "值得一提的是",
    "希望這對你有幫助",
    "以下是修改後的版本",
    "在當今瞬息萬變的時代",
    "在當今這個時代",
    "隨著人工智慧的快速發展",
    "隨著 AI 快速發展",
    "毫無疑問",
    "說到底",
    "好問題",
)

# Words that mark a paragraph structure but rarely carry content. They are
# only dropped when they start a line.
CONNECTIVES: tuple[str, ...] = ("首先", "其次", "最後")

# When a term is followed by one of these, the writer is talking about the
# word, not using it.
DISCUSSION_MARKERS = ("這個詞", "這個字", "這個說法", "這個概念", "一詞", "這種說法")
