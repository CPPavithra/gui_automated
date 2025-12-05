# tests_funcs.py
import pandas as pd
import time
import os
from utils.logger import get_logger
LOG = get_logger(__name__)

OUTDIR = os.path.join(os.path.dirname(__file__), "outputs")
os.makedirs(OUTDIR, exist_ok=True)

def _make_sample_excel(filename):
    # create two sheets with sample results; column 'result' has 'OK'/'NOT OK'
    df1 = pd.DataFrame({
        "measurement": [f"m{i}" for i in range(1, 11)],
        "value": [round(1.0 + i*0.1, 3) for i in range(10)],
        "result": ["OK"]*8 + ["NOT OK"]*2
    })
    df2 = pd.DataFrame({
        "test_point": [f"p{i}" for i in range(1, 6)],
        "value": [round(2.0 + i*0.2, 3) for i in range(5)],
        "result": ["OK","OK","NOT OK","OK","NOT OK"]
    })
    with pd.ExcelWriter(filename, engine="openpyxl") as writer:
        df1.to_excel(writer, sheet_name="sheet1", index=False)
        df2.to_excel(writer, sheet_name="sheet2", index=False)

def health_main(params):
    """
    Simulated Initial Health Check.
    Writes an Excel with multiple sheets and returns summary.
    """
    LOG.info(f"Running health_main with {params}")
    time.sleep(1)  # simulate time
    ts = time.strftime("%Y%m%d_%H%M%S")
    fname = os.path.join(OUTDIR, f"health_result_{ts}.xlsx")
    _make_sample_excel(fname)
    # compute counts
    import pandas as pd
    xl = pd.read_excel(fname, sheet_name=None)
    total_ok = 0
    total_not = 0
    for name, df in xl.items():
        if "result" in df.columns:
            total_ok += (df["result"] == "OK").sum()
            total_not += (df["result"] != "OK").sum()
    summary = {
        "test": "Initial Health Check",
        "file": fname,
        "sheets": list(xl.keys()),
        "ok": int(total_ok),
        "not_ok": int(total_not)
    }
    LOG.info(f"Health finished: {summary}")
    return summary

def linearity_main(params):
    """
    Simulated Linearity Test.
    """
    LOG.info(f"Running linearity_main with {params}")
    time.sleep(1.5)
    ts = time.strftime("%Y%m%d_%H%M%S")
    fname = os.path.join(OUTDIR, f"linearity_result_{ts}.xlsx")
    _make_sample_excel(fname)
    import pandas as pd
    xl = pd.read_excel(fname, sheet_name=None)
    total_ok = 0
    total_not = 0
    for name, df in xl.items():
        if "result" in df.columns:
            total_ok += (df["result"] == "OK").sum()
            total_not += (df["result"] != "OK").sum()
    summary = {
        "test": "Linearity Test",
        "file": fname,
        "sheets": list(xl.keys()),
        "ok": int(total_ok),
        "not_ok": int(total_not)
    }
    LOG.info(f"Linearity finished: {summary}")
    return summary

# placeholders for other tests
def frequency_main(params):
    time.sleep(0.5)
    return {"test":"Frequency Test","file":None,"sheets":[],"ok":0,"not_ok":0}

def step_response_main(params):
    time.sleep(0.5)
    return {"test":"Step Response Test","file":None,"sheets":[],"ok":0,"not_ok":0}

def fdi_checks_main(params):
    time.sleep(0.5)
    return {"test":"FDI Checks","file":None,"sheets":[],"ok":0,"not_ok":0}
