# Topic 08 - Encrypted Traffic App Classifier

Project `security-agents` phân loại ứng dụng từ encrypted traffic mà không giải mã payload. Đề tài tập trung vào việc đọc lưu lượng TLS/HTTPS từ PCAP, tạo đặc trưng theo thời gian/kích thuớc gói tin, train mô hình Random Forest, dự đoán loại ứng dụng và phát hiện tỉ lệ ứng dụng bất thường.

## 1. Mo ta ngan

He thong nhan vao (input):

- Raw dataset co label ung dung: `.pi/data/raw_dataset.csv`
- PCAP can phan tich: `.pi/data/pcaps/sample_input.pcap`

He thong tao ra (output):

- File training: `.pi/data/training_flows.csv`
- File packet records: `.pi/data/extracted_flows.csv`
- File features: `.pi/data/features.csv`
- Model Random Forest: `results/app_classifier_model.pkl`
- Ket qua phan loai: `.pi/triage/classification_result.json`
- Bao cao bat thuong: `.pi/triage/unusual_mix_report.json`
- Bao cao tong hop: `results/result.md` va `ket_qua.md`

## 2. So do workflow mo ta de tai

```mermaid
flowchart TD
    A["Input 1: raw_dataset.csv"] --> B["download_dataset.py"]
    P["Input 2: sample_input.pcap"] --> B

    B --> C["training_flows.csv"]
    B --> D["sample_input.pcap da san sang"]

    D --> E["Branch A: extract_tls_flows.py"]
    E --> F["extracted_flows.csv<br/>packet records TCP/443 va UDP/443"]
    F --> G["compute_flow_features.py"]
    G --> H["features.csv<br/>12 flow features"]

    C --> I["Branch B: train_model.py"]
    I --> J["Random Forest model"]
    I --> K["metrics.json va confusion_matrix.png"]

    H --> L["Merge: classify_app.py"]
    J --> L
    L --> M["classification_result.json"]
    L --> N["app_mix_summary.json"]

    M --> O["deepseek_triage.py"]
    N --> O
    O --> Q{"Co DeepSeek API key hop le?"}
    Q -->|Co| R["LLM triage"]
    Q -->|Khong| S["Rule-based fallback"]
    R --> T["unusual_mix_report.json"]
    S --> T

    T --> U["generate_report.py"]
    K --> U
    N --> U
    U --> V["results/result.md"]
    U --> W["ket_qua.md"]

    classDef input fill:#e8f3ff,stroke:#2563eb,color:#111827;
    classDef process fill:#f8fafc,stroke:#64748b,color:#111827;
    classDef output fill:#ecfdf5,stroke:#059669,color:#111827;
    classDef decision fill:#fff7ed,stroke:#ea580c,color:#111827;

    class A,P input;
    class B,E,G,I,L,O,U process;
    class C,D,F,H,J,K,M,N,T,V,W output;
    class Q decision;
```

## 3. Luong hoat dong tung phase

### Phase 0 - Chuan bi du lieu

File: `scripts/download_dataset.py`

Nhiem vu:

- Doc `.pi/data/raw_dataset.csv`.
- Kiem tra kich thuoc CSV truoc khi doc.
- Chuyen raw dataset ve 12 cot feature dung cho model.
- Tao `.pi/data/training_flows.csv`.
- Kiem tra PCAP dau vao `.pi/data/pcaps/sample_input.pcap`.

Luu y moi: synthetic fallback khong con tu dong chay. Neu chi demo bang du lieu gia lap, can bat:

```powershell
$env:ALLOW_SYNTHETIC_FALLBACK = "true"
```

### Phase 1 - Hai nhanh song song

Nhanh A: xu ly PCAP

- `extract_tls_flows.py` doc PCAP bang Scapy.
- Chi loc TCP/443 va UDP/443.
- Gom packet thanh flow bang 5-tuple.
- Ghi `.pi/data/extracted_flows.csv`.
- `compute_flow_features.py` tinh 12 flow features va ghi `.pi/data/features.csv`.

Nhanh B: train model

- `train_model.py` doc `.pi/data/training_flows.csv`.
- Train RandomForestClassifier.
- Ghi model va metrics vao `results/`.

### Phase 2 - Merge va phan loai

File: `scripts/classify_app.py`

Nhiem vu:

- Doc `features.csv`.
- Doc model da train.
- Du doan application type cho tung flow.
- Tao `classification_result.json`.
- Tong hop ti le tung nhom ung dung trong `app_mix_summary.json`.

### Phase 3 - Triage bat thuong

File: `scripts/deepseek_triage.py`

Nhiem vu:

- Doc ket qua phan loai va ti le ung dung.
- Neu co `DEEPSEEK_API_KEY`, goi DeepSeek de phan tich.
- Neu khong co API key hop le, dung rule-based fallback.
- Ghi `.pi/triage/unusual_mix_report.json`.

### Phase 4 - Tao bao cao

File: `scripts/generate_report.py`

Nhiem vu:

- Gom metrics, classification summary va triage result.
- Tao `results/result.md`.
- Tao `ket_qua.md`.

## 4. Input va output chinh

| Buoc | Input | Output |
| --- | --- | --- |
| Chuan bi dataset | `.pi/data/raw_dataset.csv` | `.pi/data/training_flows.csv` |
| Extract PCAP | `.pi/data/pcaps/sample_input.pcap` | `.pi/data/extracted_flows.csv`, `.pi/data/pcap_profile.json` |
| Compute features | `.pi/data/extracted_flows.csv` | `.pi/data/features.csv` |
| Train model | `.pi/data/training_flows.csv` | `results/app_classifier_model.pkl`, `results/metrics.json` |
| Classify | `.pi/data/features.csv`, model | `.pi/triage/classification_result.json`, `results/app_mix_summary.json` |
| Triage | classification summary | `.pi/triage/unusual_mix_report.json` |
| Report | metrics + triage | `results/result.md`, `ket_qua.md` |

## 5. Cau truc thu muc

```text
security-agents/
├── scripts/
│   ├── common_utils.py
│   ├── download_dataset.py
│   ├── extract_tls_flows.py
│   ├── compute_flow_features.py
│   ├── train_model.py
│   ├── classify_app.py
│   ├── deepseek_triage.py
│   ├── generate_report.py
│   └── run_pipeline.py
├── .pi/
│   ├── data/
│   ├── logs/
│   └── triage/
├── results/
├── report/
├── legacy/
├── requirements.txt
├── requirements.lock.txt
├── run_pipeline.py
└── README.md
```

## 6. Cai dat

```powershell
cd D:\security-agents
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Dependency da duoc pin version trong `requirements.txt`. Lockfile nam o `requirements.lock.txt`.

Kiem tra dependency co lo hong da biet:

```powershell
python -m pip_audit -r requirements.txt
```

## 7. Cau hinh tuy chon

### DeepSeek

Co the dat file `.env` trong thu muc `scripts/`:

```text
DEEPSEEK_API_KEY=<your_deepseek_api_key>
DEEPSEEK_TRIAGE_MODEL=deepseek-chat
```

Khong dua API key that len Git.

### Synthetic fallback

Mac dinh project uu tien du lieu that va khong tu fallback synthetic. Chi bat fallback khi demo:

```powershell
$env:ALLOW_SYNTHETIC_FALLBACK = "true"
```

Sau khi demo, tat bien moi truong:

```powershell
Remove-Item Env:\ALLOW_SYNTHETIC_FALLBACK
```

## 8. Cach chay

Chay toan bo pipeline:

```powershell
python scripts/run_pipeline.py
```

Hoac dung wrapper o thu muc goc:

```powershell
python run_pipeline.py
```

Chay tung buoc:

```powershell
python scripts/download_dataset.py
python scripts/extract_tls_flows.py
python scripts/compute_flow_features.py
python scripts/train_model.py
python scripts/classify_app.py
python scripts/deepseek_triage.py
python scripts/generate_report.py
```


## 9. Ket qua hien tai

Voi artifact hien co trong project:

- Raw/training rows: `59,706`
- PCAP: `46,131` packets
- TLS/HTTPS packet records: `11,607`
- TLS/HTTPS flows: `71`
- Model accuracy: khoang `0.9003`
- F1 macro: khoang `0.8911`

## 10. Prompt mau

```text
Run Topic 08 encrypted traffic app classifier with a parallel seam:
Branch A extracts TLS/HTTPS flows and computes flow features.
Branch B trains RandomForest from labeled training CSV.
After both branches finish, classify app type, triage unusual application mixes with DeepSeek or rule-based fallback, and generate the final report.
```

