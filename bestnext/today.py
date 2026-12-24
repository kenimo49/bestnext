"""毎朝の文章を標準出力に出す — report.today_text をそのまま出す。

    python3 -m bestnext.today                          # 今日
    python3 -m bestnext.today --date 2026-12-24 --n 3  # 日付と必須の数を指定

台帳の置き場所 (BESTNEXT_DATA) が無いときは、標準エラーに置き場所を出して終了コード 1。
"""
import argparse, sys

from bestnext import report, store


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", help="判定する日 (YYYY-MM-DD)。省くと今日")
    ap.add_argument("--n", type=int, default=3, help="必須の数 (既定 3)")
    a = ap.parse_args(argv)
    try:
        print(report.today_text(n=a.n, on=a.date))
    except store.StoreError as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
