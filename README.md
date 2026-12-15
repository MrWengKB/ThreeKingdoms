# 三國志編年

把陳壽《三國志》正文逐句標注公元年份，按年重排成網站；每年附《資治通鑑》同年原文，裴松之注以彈窗顯示。

- 工作方案、資料格式、斷年規則與進度：見 [HANDOVER.md](HANDOVER.md)
- 重新生成：

```bash
python3 scripts/parse_sgz.py 01          # 切句、分離裴注 → data/sgz/wei01.json
python3 scripts/date_auto.py wei01       # 自動斷年 + 人工校訂 → data/dated/wei01.json
python3 scripts/parse_tongjian.py        # 通鑑按年切開 → data/tongjian/years.json
python3 scripts/build_site.py            # 生成 index.html、years/、juan/
```
