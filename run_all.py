"""Run the whole project: simulate, build and test the tables, model, workbook, charts, checks."""

import os
import subprocess
import sys

os.environ["DBT_PROFILES_DIR"] = "."
os.environ["PYTHONUTF8"] = "1"
for step in (["src/generate_data.py"], ["-m", "dbt.cli.main", "build"], ["src/churn_model.py"],
             ["src/build_workbook.py"], ["src/make_charts.py"], ["-m", "unittest", "discover", "-s", "src", "-v"]):
    print("\n==>", *step, flush=True)
    subprocess.run([sys.executable, *step], check=True)
