#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""抓取同花顺热股榜(1小时/A股)Top100 并保存 JSON。纯标准库，无第三方依赖。

运行环境：GitHub Actions（ubuntu-latest / python 3.11）或任意本机 Python 3.9+。
输出：
  hot_hour_log/ths_hot_hour_YYYYMMDD_HHMM.json   （按北京时间命名，含 fetched_at/fetched_epoch）
  hot_hour_log/latest.json                       （最近一次抓取副本）
"""
import json
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

API = ("https://dq.10jqka.com.cn/fuyao/hot_list_data/out/hot_list/v1/stock"
       "?stock_type=a&type=hour&list_type=normal")
UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 "
      "(KHTML, like Gecko) Mobile/15E148")
BJ = timezone(timedelta(hours=8))
ROOT = Path(__file__).resolve().parent
OUT_DIR = ROOT / "hot_hour_log"


def fetch_once():
    req = urllib.request.Request(API, headers={"User-Agent": UA, "Referer": "https://eq.10jqka.com.cn/"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main():
    now = datetime.now(BJ)
    stamp = now.strftime("%Y%m%d_%H%M")
    last_err = ""
    for attempt in range(1, 6):
        try:
            data = fetch_once()
            stocks = (data.get("data") or {}).get("stock_list") or []
            if data.get("status_code") == 0 and len(stocks) == 100:
                data["fetched_at"] = now.isoformat(timespec="seconds")
                data["fetched_epoch"] = int(now.timestamp())
                data["source"] = API
                OUT_DIR.mkdir(parents=True, exist_ok=True)
                text = json.dumps(data, ensure_ascii=False, indent=1)
                out = OUT_DIR / f"ths_hot_hour_{stamp}.json"
                out.write_text(text, encoding="utf-8")
                (OUT_DIR / "latest.json").write_text(text, encoding="utf-8")
                print("OK", out.name, "count=", len(stocks), "top=", stocks[0].get("name"),
                      stocks[0].get("rise_and_fall"))
                return 0
            last_err = f"bad payload: status_code={data.get('status_code')} count={len(stocks)}"
        except Exception as e:  # noqa: BLE001
            last_err = repr(e)
        print(f"attempt {attempt} failed: {last_err}", file=sys.stderr)
        time.sleep(5 * attempt)
    print("FAILED:", last_err, file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
