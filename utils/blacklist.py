"""
utils/blacklist.py - 黑名單狀態模組 v1.0
變更簡述：2026-12-24 新建。黑名單自 config.yaml 遷移至獨立狀態檔 blacklist_state.json，
          供 GitHub Actions auto-commit 持久化（解決 Telegram 按鈕反饋在 Actions 容器內寫入遺失的問題）。
          config.yaml 的 global_exclude 保留為「靜態人工排除」來源，兩者執行時合併。
"""
import os
import json
from datetime import datetime

# 專案根目錄（utils/ 的上一層）
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLACKLIST_PATH = os.path.join(_PROJECT_ROOT, "blacklist_state.json")


def load_keywords() -> list:
    """讀取動態黑名單關鍵詞；檔案不存在或損毀時回傳空串列（不中斷主流程）。"""
    if not os.path.exists(BLACKLIST_PATH):
        return []
    try:
        with open(BLACKLIST_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        kws = data.get("keywords", [])
        return kws if isinstance(kws, list) else []
    except Exception as e:
        print(f"[黑名單] 讀取 {BLACKLIST_PATH} 失敗，略過: {e}")
        return []


def add_keywords(new_keywords: list, static_excludes=()) -> list:
    """
    將新關鍵詞寫入 blacklist_state.json（去重、原子寫入）。
    - 已存在於狀態檔、或已存在於靜態排除清單 (config.yaml global_exclude) 者不重複寫入。
    - 回傳「真正新增」的關鍵詞串列；無新增時回傳空串列且不寫檔。
    """
    current = load_keywords()
    current_set = set(current)
    static_set = set(static_excludes or [])
    added = []
    for kw in new_keywords:
        kw = (kw or "").strip()
        if kw and kw not in current_set and kw not in static_set:
            current_set.add(kw)
            current.append(kw)
            added.append(kw)
    if added:
        payload = {
            "updated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "keywords": current,
        }
        tmp_path = BLACKLIST_PATH + ".tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
            f.write("\n")
        os.replace(tmp_path, BLACKLIST_PATH)
    return added


def get_merged_exclude(config: dict) -> list:
    """合併靜態排除（config.yaml global_exclude）與動態黑名單（狀態檔），保持順序去重。"""
    merged = []
    seen = set()
    for ex in (config.get("global_exclude") or []):
        ex = (ex or "").strip()
        if ex and ex not in seen:
            seen.add(ex)
            merged.append(ex)
    for kw in load_keywords():
        kw = (kw or "").strip()
        if kw and kw not in seen:
            seen.add(kw)
            merged.append(kw)
    return merged