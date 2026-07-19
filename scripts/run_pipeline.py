from __future__ import annotations

import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from common_utils import cau_hinh_log, tao_thu_muc_can_thiet


THU_MUC_GOC = Path(__file__).resolve().parents[1]
PYTHON = sys.executable
SCRIPT_CHO_PHEP = {
    "download_dataset.py",
    "extract_tls_flows.py",
    "compute_flow_features.py",
    "train_model.py",
    "classify_app.py",
    "deepseek_triage.py",
    "generate_report.py",
}


def chay_script(ten_script: str, timeout_giay: int = 600) -> None:
    if ten_script not in SCRIPT_CHO_PHEP:
        raise ValueError(f"Script khong duoc phep chay: {ten_script}")

    try:
        ket_qua = subprocess.run(
            [PYTHON, f"scripts/{ten_script}"],
            cwd=THU_MUC_GOC,
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout_giay,
        )
    except subprocess.TimeoutExpired as loi:
        raise RuntimeError(
            f"Script {ten_script} vuot timeout {timeout_giay} giay"
        ) from loi

    if ket_qua.returncode != 0:
        raise RuntimeError(
            f"Script loi: {ten_script}\n"
            f"stdout={ket_qua.stdout[-2000:]}\n"
            f"stderr={ket_qua.stderr[-2000:]}"
        )


def branch_a_extract_va_features() -> str:
    chay_script("extract_tls_flows.py")
    chay_script("compute_flow_features.py")
    return "branch_a_done"


def branch_b_train_model() -> str:
    chay_script("train_model.py")
    return "branch_b_done"


def main() -> None:
    logger = cau_hinh_log("run_pipeline")
    tao_thu_muc_can_thiet()
    logger.info("Bat dau Topic 08 pipeline.")

    chay_script("download_dataset.py")
    logger.info("Da chuan bi training CSV va sample PCAP/fallback.")

    with ThreadPoolExecutor(max_workers=2) as executor:
        future_a = executor.submit(branch_a_extract_va_features)
        future_b = executor.submit(branch_b_train_model)
        logger.info("Parallel seam started: Branch A extract+features, Branch B train model.")
        future_a.result()
        future_b.result()
        logger.info("Parallel seam completed.")

    for script in ["classify_app.py", "deepseek_triage.py", "generate_report.py"]:
        chay_script(script)
    logger.info("Pipeline hoan tat.")


if __name__ == "__main__":
    main()
