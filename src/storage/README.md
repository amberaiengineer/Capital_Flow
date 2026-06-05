| Path | Purpose |
|------|---------|
| `data/stock_panel.csv` | OHLCV for **AAPL, META, GOOGL, NVDA, MSFT** |
| `data/news/{TICKER}/` | Optional monthly sentiment CSVs |
| `simulations/` | Exported forecast CSVs for comparison charts |
| `output/` | Pipeline reports and HTML (generated) |

Bootstrap panel:

```bash
python -m src.cli.bootstrap
```
