# board: the review board skills (source)

The India day-trader review board as Claude skills: the chair
`india-board` and nine seats. They live here, not at the repo root, so the
pack itself stays at eleven trading skills.

| Folder | Seat |
| --- | --- |
| `india-board` | 10 CHR Chair (runs the board), plus `references/member-report.md` (the shared review format) |
| `india-board-market` | 01 MKT NSE Market Practitioner |
| `india-board-quant` | 02 QNT Quantitative Analyst |
| `india-board-risk` | 03 RSK Risk Manager |
| `india-board-execution` | 04 EXE Execution and Cost Analyst |
| `india-board-engineer` | 05 ENG Software and Reliability Engineer |
| `india-board-security` | 06 SEC Security Officer |
| `india-board-swing` | 07 SWG Swing Trader |
| `india-board-coach` | 08 PSY Trading Coach (behaviour) |
| `india-board-compliance` | 09 CMP Compliance and Tax |

Install (and again after editing any of them):

```powershell
powershell -ExecutionPolicy Bypass -File board\install.ps1
```

Members, human reviewers, cadence and the decision rule:
[docs/board-reviews/MEMBERS.md](../docs/board-reviews/MEMBERS.md).
