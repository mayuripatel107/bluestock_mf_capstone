"""Master run script: ETL -> SQL queries -> metrics -> advanced analytics -> EDA charts.

Run:  python run_pipeline.py            (add --skip-eda to skip the 15 EDA charts)
"""
import os
import runpy
import sys
from pathlib import Path

os.environ.setdefault("MPLBACKEND", "Agg")            # no pop-up windows
sys.path.insert(0, str(Path(__file__).parent / "scripts"))

import advanced_analytics, compute_metrics, etl_pipeline, run_queries  # noqa: E402

if __name__ == "__main__":
    etl_pipeline.main()
    run_queries.main()
    compute_metrics.main()
    advanced_analytics.main()
    if "--skip-eda" not in sys.argv:
        runpy.run_path(str(Path(__file__).parent / "scripts" / "eda_analysis.py"))
    print("\nDone. Launch the dashboard:  streamlit run dashboard/streamlit_app.py")
