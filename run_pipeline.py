from pathlib import Path
import sys


THU_MUC_GOC = Path(__file__).resolve().parent
sys.path.insert(0, str(THU_MUC_GOC / "scripts"))

from run_pipeline import main  # noqa: E402


if __name__ == "__main__":
    main()
