# S19 • Offline lab report comparison

This standard-library utility compares two independently prepared UTF-8 CSV files. It cannot collect, decode or verify the provenance of either input. Use only the authorized laboratory source under [ADR-0008](../../docs/decisions/ADR-0008-lab-broadcast.md). Keep real reports out of Git.

Run from the repository root with Python 3.12.

```
python research/s19/compare_lab.py research/s19/reference.csv research/s19/observed-example.csv
```

The fictional example deliberately fails two cases. A stale identity and an unexpected observation remain visible. Exit codes are 0 for equal, 1 for differences and 2 for invalid input. A matching report alone never proves reception. Timing and expiry are judged by the operator before preparing the observations.

Use the example headers exactly. Use a unique numeric case, state present or absent, three MCC digits, two or three MNC digits, decimal LAC and cell ID. For absent leave the four fields blank. The tool reports aggregate counts only. No serials, locations, user identifiers, traffic or raw captures belong in the input.

**עברית** — השוו קובץ ייחוס וקובץ תוצאות נפרדים. בדוגמה הבדיונית יש בכוונה שתי אי־התאמות מתוך ארבע בדיקות. קובץ חסר אינו נחשב להיעדר אות. הכלי אינו חלק ממתקין Windows.
