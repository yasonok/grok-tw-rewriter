# grok-tw-rewriter

把 AI 寫出來的中文改成像人寫的。先跑一遍固定規則：中國用語換成台灣用語
（影片、軟體、網路、資料這類）、中文句子的半形標點改全形、刪掉沒內容的套話。
有設定 `XAI_API_KEY` 才會再叫模型修一次文字；沒有也能用，它會自己說明只跑了規則。

[English](README.md)

## 安裝

需要 Python 3.9 以上，CI 用 3.9、3.11、3.13 跑測試。執行時只用標準函式庫，`requirements.txt` 裡的 `pytest`
跟 `ruff` 是跑測試跟檢查時才會用到。

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux
pip install -r requirements.txt
```

## 怎麼用

```bash
# 直接改一段文字
python -m grok_tw.cli "這個方法很簡單, 而且很快"

# 從檔案讀進來，只跑規則，不呼叫模型
python -m grok_tw.cli --file draft.md --offline

# 輸出 JSON，或把結果寫進檔案
python -m grok_tw.cli "文字" --json
python -m grok_tw.cli "文字" --out rewritten.md

# 開本機網頁，預設 http://127.0.0.1:8080
python -m grok_tw.web --port 8080
```

網頁只綁在 `127.0.0.1`，貼上文字按「改寫」就好。

## 設定

| 環境變數 | 預設 | 用途 |
| --- | --- | --- |
| `XAI_API_KEY` | （未設定） | 金鑰，只從環境變數讀 |
| `XAI_BASE_URL` | `https://api.x.ai/v1` | OpenAI 相容的端點 |
| `XAI_MODEL` | `grok-4` | 模型名稱 |

沒設定金鑰就跑離線規則，結果裡會寫明。

## 測試

```bash
python -m pytest -v
ruff check .
```

測試不會連到真的 API：模型端點不是被換掉，就是用 `127.0.0.1` 上隨機埠的假伺服器。

## 授權

MIT，細節看 [LICENSE](LICENSE)。
