# Small helper tools

| Tool | What it does | Use |
|---|---|---|
| `gen_watchdog.py` | Stops a hung CARLA generator child, so that `run.py --supervise` resumes the run | `python crashtwin/scripts/tools/gen_watchdog.py outputs/sim_v2/<run>/run_log.jsonl <done-marker>` |
| `render_pdf.ps1` | Renders every page of a PDF to PNG with the PDF engine built into Windows (no extra install). Useful for checking the paper's layout. | `powershell -File crashtwin\scripts\tools\render_pdf.ps1 -PdfPath crashtwin\paper\latex\main.pdf -OutDir C:\tmp\pages -Width 1400` |
| `report_to_html.py` | Turns a Markdown report into a printable HTML page; print it to PDF with Edge or Chrome. Needs `pip install markdown`. | `python crashtwin/scripts/tools/report_to_html.py crashtwin/docs/MetriCrash_project_report.md report.html` |
