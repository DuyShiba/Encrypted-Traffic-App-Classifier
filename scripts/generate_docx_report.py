from __future__ import annotations

import json
import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor


THU_MUC_GOC = Path(__file__).resolve().parents[1]
THU_MUC_BAO_CAO = THU_MUC_GOC / "report"
DUONG_DAN_DOCX = THU_MUC_BAO_CAO / "BaoCao_FinalProject_Topic08_EncryptedTrafficAppClassifier.docx"


def doc_json_tuy_chon(duong_dan_tuong_doi: str, mac_dinh: dict | None = None) -> dict:
    duong_dan = THU_MUC_GOC / duong_dan_tuong_doi
    if not duong_dan.exists():
        return mac_dinh or {}
    return json.loads(duong_dan.read_text(encoding="utf-8"))


def doc_text_tuy_chon(duong_dan_tuong_doi: str) -> str:
    duong_dan = THU_MUC_GOC / duong_dan_tuong_doi
    if not duong_dan.exists():
        return ""
    return duong_dan.read_text(encoding="utf-8", errors="replace")


def dat_font_run(run, co_chu: float = 13, in_dam: bool = False, monospace: bool = False) -> None:
    ten_font = "Consolas" if monospace else "Times New Roman"
    run.font.name = ten_font
    run._element.rPr.rFonts.set(qn("w:eastAsia"), ten_font)
    run.font.size = Pt(co_chu)
    run.font.bold = in_dam
    run.font.color.rgb = RGBColor(0, 0, 0)


def cau_hinh_style(doc: Document) -> None:
    for ten_style in ["Normal", "Heading 1", "Heading 2", "Heading 3"]:
        style = doc.styles[ten_style]
        style.font.name = "Times New Roman"
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
        style.font.color.rgb = RGBColor(0, 0, 0)
    doc.styles["Normal"].font.size = Pt(13)


def them_doan(doc: Document, noi_dung: str, can_deu: bool = True) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_after = Pt(6)
    if can_deu:
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    run = p.add_run(noi_dung)
    dat_font_run(run, 13, False)


def them_bullet(doc: Document, noi_dung: str) -> None:
    p = doc.add_paragraph(style=None)
    p.paragraph_format.left_indent = Cm(0.6)
    p.paragraph_format.first_line_indent = Cm(-0.3)
    p.paragraph_format.space_after = Pt(3)
    run = p.add_run(f"- {noi_dung}")
    dat_font_run(run, 13, False)


def them_heading(doc: Document, noi_dung: str, cap: int) -> None:
    p = doc.add_heading(noi_dung, level=cap)
    p.paragraph_format.space_before = Pt(8 if cap == 1 else 4)
    p.paragraph_format.space_after = Pt(6)
    for run in p.runs:
        dat_font_run(run, 14 if cap == 1 else 13.5, True)


def them_bang(doc: Document, headers: list[str], rows: list[list[str]], widths: list[float] | None = None) -> None:
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    for i, header in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = header
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        for para in cell.paragraphs:
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in para.runs:
                dat_font_run(run, 11.5, True)
    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            cells[i].text = str(value)
            cells[i].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
            for para in cells[i].paragraphs:
                para.paragraph_format.space_after = Pt(2)
                for run in para.runs:
                    dat_font_run(run, 11, False)
    if widths:
        for row in table.rows:
            for i, width in enumerate(widths):
                row.cells[i].width = Cm(width)
    doc.add_paragraph()


def them_code_block(doc: Document, tieu_de: str, code: str) -> None:
    them_heading(doc, tieu_de, 3)
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.4)
    p.paragraph_format.right_indent = Cm(0.2)
    p.paragraph_format.space_after = Pt(8)
    for idx, dong in enumerate(code.strip().splitlines()):
        if idx > 0:
            p.add_run("\n")
        run = p.add_run(dong[:115])
        dat_font_run(run, 9.5, False, monospace=True)


def lay_doan_code(ten_file: str, tu_khoa: list[str], so_dong_toi_da: int = 24) -> str:
    noi_dung = doc_text_tuy_chon(f"scripts/{ten_file}")
    if not noi_dung:
        return "# Không tìm thấy script."
    cac_dong = noi_dung.splitlines()
    ket_qua: list[str] = []
    for i, dong in enumerate(cac_dong):
        if any(tu in dong for tu in tu_khoa):
            bat_dau = max(0, i - 2)
            ket_thuc = min(len(cac_dong), i + 8)
            for dong_chon in cac_dong[bat_dau:ket_thuc]:
                if dong_chon not in ket_qua:
                    ket_qua.append(dong_chon)
        if len(ket_qua) >= so_dong_toi_da:
            break
    return "\n".join(ket_qua[:so_dong_toi_da]) or "\n".join(cac_dong[:so_dong_toi_da])


def lay_mo_ta_skill(duong_dan_skill: Path) -> str:
    noi_dung = duong_dan_skill.read_text(encoding="utf-8", errors="replace")
    match = re.search(r"## Description\s+(.*?)(?:\n## |\Z)", noi_dung, flags=re.S)
    return " ".join(match.group(1).strip().split()) if match else ""


def lay_frontmatter_agent(duong_dan_agent: Path) -> dict[str, str]:
    noi_dung = duong_dan_agent.read_text(encoding="utf-8", errors="replace")
    match = re.match(r"---\s*(.*?)\s*---", noi_dung, flags=re.S)
    ket_qua: dict[str, str] = {}
    if not match:
        return ket_qua
    key_hien_tai = ""
    for dong in match.group(1).splitlines():
        if ":" in dong and not dong.startswith("  -"):
            key, value = dong.split(":", 1)
            key_hien_tai = key.strip()
            ket_qua[key_hien_tai] = value.strip()
        elif dong.strip().startswith("-") and key_hien_tai:
            ket_qua[key_hien_tai] = (ket_qua.get(key_hien_tai, "") + " " + dong.strip()).strip()
    return ket_qua


def tao_bao_cao() -> Path:
    THU_MUC_BAO_CAO.mkdir(parents=True, exist_ok=True)
    metrics = doc_json_tuy_chon("results/metrics.json")
    app_mix = doc_json_tuy_chon("results/app_mix_summary.json")
    classification = doc_json_tuy_chon(".pi/triage/classification_result.json")
    unusual = doc_json_tuy_chon(".pi/triage/unusual_mix_report.json")

    doc = Document()
    cau_hinh_style(doc)
    section = doc.sections[0]
    section.top_margin = Cm(2)
    section.bottom_margin = Cm(2)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("BÁO CÁO FINAL PROJECT\nTOPIC 08 — ENCRYPTED TRAFFIC APP CLASSIFIER")
    dat_font_run(run, 18, True)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("Phân loại ứng dụng từ lưu lượng TLS/HTTPS mã hóa bằng đặc trưng thời gian và kích thước")
    dat_font_run(run, 13, False)

    doc.add_paragraph()
    them_heading(doc, "MỤC LỤC", 1)
    for dong in [
        "I. Tổng quan về vấn đề của đề tài, mục tiêu, phân công nhiệm vụ",
        "II. Nội dung",
        "III. Đánh giá kết quả, kết luận",
        "IV. Tài liệu hoặc link tham khảo",
    ]:
        them_doan(doc, dong, can_deu=False)

    them_heading(doc, "I. TỔNG QUAN VỀ VẤN ĐỀ CỦA ĐỀ TÀI, MỤC TIÊU, PHÂN CÔNG NHIỆM VỤ", 1)
    them_heading(doc, "1. Tổng quan đề tài", 2)
    them_doan(doc, "Encrypted traffic là lưu lượng mạng đã được bảo vệ bởi các giao thức như TLS/HTTPS hoặc QUIC. Nội dung payload được mã hóa nên người quan sát mạng không thể đọc trực tiếp dữ liệu ứng dụng. Trong thực tế, đây là đặc điểm cần thiết để bảo vệ quyền riêng tư, nhưng đồng thời làm cho bài toán giám sát và phân loại ứng dụng trở nên khó hơn.")
    them_doan(doc, "Project không giải mã payload HTTPS/TLS. Thay vào đó, hệ thống chỉ dùng metadata và các đặc trưng thống kê như thời lượng flow, số lượng packet, tổng byte, kích thước packet và khoảng thời gian giữa các packet. Cách tiếp cận này phù hợp với nguyên tắc phân tích bảo mật không xâm phạm nội dung người dùng.")
    them_doan(doc, "Bài toán chính là phân loại application type dựa trên timing và size-based features. Mô hình Random Forest được chọn vì có khả năng xử lý dữ liệu dạng bảng tốt, tương đối bền với nhiễu và dễ đánh giá thông qua accuracy, classification report và confusion matrix. Sau khi phân loại, DeepSeek hoặc rule-based fallback được dùng để nhận xét application mix và flag các dấu hiệu bất thường.")
    them_heading(doc, "2. Mục tiêu project", 2)
    for item in [
        "Trích xuất TLS/HTTPS flows từ PCAP, ưu tiên TCP/443 và UDP/443.",
        "Gom packet thành flow theo 5-tuple mà không giải mã payload.",
        "Tính các đặc trưng timing và size-based phục vụ machine learning.",
        "Train RandomForestClassifier từ labeled training CSV.",
        "Phân loại application type và tổng hợp application mix.",
        "Triage unusual application mixes bằng DeepSeek nếu có API key, hoặc rule-based fallback nếu DeepSeek không khả dụng.",
        "Tạo báo cáo kết quả từ các artifact hiện có trong project.",
    ]:
        them_bullet(doc, item)
    them_heading(doc, "3. Phân công nhiệm vụ", 2)
    them_bang(
        doc,
        ["STT", "Thành viên", "Nhiệm vụ", "Sản phẩm"],
        [
            [
                "1",
                "Anh Duy",
                "Phụ trách chuẩn bị dataset, PCAP/flow extraction, feature engineering, utility dùng chung và điều phối pipeline.",
                "training_flows.csv, extracted_flows.csv, features.csv, run.log, audit.log",
            ],
            [
                "2",
                "Hoàng Khang",
                "Phụ trách training Random Forest, classification, DeepSeek/rule-based triage, tạo báo cáo và kiểm tra artifact.",
                "model.pkl, metrics.json, confusion_matrix.png, classification_result.json, unusual_mix_report.json, result.md, báo cáo Word",
            ],
        ],
        [1.2, 3.2, 8.0, 5.0],
    )

    them_heading(doc, "II. NỘI DUNG", 1)
    them_heading(doc, "1. Pipeline", 2)
    them_doan(doc, "Pipeline gồm một phase chuẩn bị dữ liệu, một đoạn xử lý song song và các bước merge tuần tự. Phase 2A và Phase 2B có thể chạy song song vì việc trích xuất flow từ PCAP không phụ thuộc vào việc train model từ training CSV. Sau khi cả hai nhánh hoàn tất, pipeline merge để classify, triage và generate report. Lợi ích chính là giảm tổng thời gian thực thi và thể hiện rõ kiến trúc security-agents có thể mở rộng.")
    them_bang(
        doc,
        ["Phase", "Mục tiêu", "Script sử dụng", "Input", "Output", "Thực thi"],
        [
            ["Phase 1", "Data Preparation", "download_dataset.py", ".pi/data/raw_dataset.csv", ".pi/data/training_flows.csv", "Tuần tự"],
            ["Phase 2A", "TLS/HTTPS Flow Extraction + Features", "extract_tls_flows.py, compute_flow_features.py", ".pi/data/pcaps/sample_input.pcap", ".pi/data/extracted_flows.csv, .pi/data/features.csv", "Song song"],
            ["Phase 2B", "Random Forest Model Training", "train_model.py", ".pi/data/training_flows.csv", "results/app_classifier_model.pkl, results/metrics.json", "Song song"],
            ["Phase 3", "Application Classification", "classify_app.py", ".pi/data/features.csv, model.pkl", ".pi/triage/classification_result.json", "Tuần tự sau merge"],
            ["Phase 4", "Unusual Mix Triage", "deepseek_triage.py", "app_mix_summary.json, classification_result.json", ".pi/triage/unusual_mix_report.json", "Tuần tự"],
            ["Phase 5", "Report Generation", "generate_report.py", "metrics, classification, triage", "results/result.md, ket_qua.md", "Tuần tự"],
        ],
        [2.2, 4.4, 4.4, 4.0, 5.0, 2.7],
    )

    them_heading(doc, "2. Scripts Python sử dụng", 2)
    script_rows = [
        ["download_dataset.py", "Chuyển raw dataset thật sang training CSV theo schema feature hiện tại; chỉ fallback synthetic nếu thiếu raw dataset.", ".pi/data/raw_dataset.csv", ".pi/data/training_flows.csv"],
        ["extract_tls_flows.py", "Đọc PCAP, lọc TCP/443 và UDP/443, gom packet theo 5-tuple.", ".pi/data/pcaps/sample_input.pcap", ".pi/data/extracted_flows.csv"],
        ["compute_flow_features.py", "Tính duration, packet count, byte, packet size, inter-arrival time và ratio.", ".pi/data/extracted_flows.csv", ".pi/data/features.csv"],
        ["train_model.py", "Train RandomForestClassifier và đánh giá model.", ".pi/data/training_flows.csv", "results/metrics.json, confusion_matrix.png"],
        ["classify_app.py", "Load model, predict application type, tổng hợp app mix.", ".pi/data/features.csv", "classification_result.json, app_mix_summary.json"],
        ["deepseek_triage.py", "Gọi DeepSeek nếu có key, fallback rule-based nếu DeepSeek không khả dụng.", "app_mix_summary.json", "unusual_mix_report.json"],
        ["generate_report.py", "Tạo báo cáo Markdown kết quả.", "metrics, triage", "results/result.md, ket_qua.md"],
        ["run_pipeline.py", "Điều phối pipeline và parallel seam bằng ThreadPoolExecutor.", "Các script pipeline", "Log và artifacts cuối"],
        ["generate_docx_report.py", "Tạo báo cáo Word từ project hiện có.", "Artifacts hiện có", "report/BaoCao_FinalProject_Topic08_EncryptedTrafficAppClassifier.docx"],
    ]
    them_bang(doc, ["Tên script", "Chức năng", "File đầu vào", "File đầu ra"], script_rows, [4.2, 7.0, 4.8, 5.2])

    them_heading(doc, "3. Skills, Agents, Chain", 2)
    skill_rows = []
    for skill_file in sorted((THU_MUC_GOC / ".pi" / "skills").glob("*/SKILL.md")):
        skill_rows.append([skill_file.parent.name, lay_mo_ta_skill(skill_file)])
    them_bang(doc, ["Skill", "Description chính"], skill_rows, [5.0, 12.0])

    agent_rows = []
    for agent_file in sorted((THU_MUC_GOC / ".pi" / "agents").glob("*.md")):
        fm = lay_frontmatter_agent(agent_file)
        agent_rows.append([
            fm.get("name", agent_file.stem),
            fm.get("skills", ""),
            fm.get("inputs", ""),
            fm.get("outputs", ""),
            fm.get("description", ""),
        ])
    them_bang(doc, ["Agent", "Skill sử dụng", "Input", "Output", "Vai trò"], agent_rows, [3.0, 3.2, 4.0, 4.5, 5.5])
    them_doan(doc, "Chain chính khai báo execution_mode là hybrid_parallel_then_sequential. Nội dung chain mô tả Phase 0 chuẩn bị dataset, Phase 1 parallel seam gồm Branch A và Branch B, sau đó merge sang classification, DeepSeek/rule-based triage và report generation.")

    them_heading(doc, "4. Packages cần thiết", 2)
    packages = [p.strip() for p in doc_text_tuy_chon("requirements.txt").splitlines() if p.strip()]
    package_map = {
        "pandas": "Xử lý dữ liệu bảng CSV.",
        "numpy": "Tính toán số học và xử lý dữ liệu số.",
        "scikit-learn": "Train Random Forest và đánh giá model.",
        "matplotlib": "Vẽ confusion matrix.",
        "joblib": "Lưu và tải model.",
        "scapy": "Đọc, phân tích và tạo sample PCAP.",
        "python-docx": "Tạo báo cáo Word .docx.",
        "pillow": "Tạo hoặc xử lý hình minh chứng nếu project cần mở rộng.",
    }
    them_bang(doc, ["Package", "Mục đích sử dụng"], [[pkg, package_map.get(pkg, "Thư viện hỗ trợ project.")] for pkg in packages], [5.0, 12.0])

    them_heading(doc, "5. Hướng dẫn sử dụng", 2)
    for line in [
        "python -m venv venv",
        "Windows: venv\\Scripts\\activate",
        "Linux/Kali/WSL: source venv/bin/activate",
        "pip install -r requirements.txt",
        "python scripts/run_pipeline.py",
        "python scripts/generate_docx_report.py",
    ]:
        them_doan(doc, line, can_deu=False)

    them_heading(doc, "6. Ví dụ prompt sử dụng", 2)
    for prompt in [
        "Run the encrypted traffic app classifier pipeline on the input PCAP.",
        "Extract TLS/HTTPS flows without decrypting payload.",
        "Compute timing and size-based features from encrypted flows.",
        "Classify application type using the trained Random Forest model.",
        "Analyze application mix and flag unusual traffic patterns.",
    ]:
        them_bullet(doc, prompt)

    them_heading(doc, "7. Đoạn code chính", 2)
    them_code_block(doc, "7.1. extract_tls_flows.py", lay_doan_code("extract_tls_flows.py", ["rdpcap", "443 not in", "_flow_key", "flow_id"]))
    them_code_block(doc, "7.2. compute_flow_features.py", lay_doan_code("compute_flow_features.py", ["duration", "packet_count", "mean_packet_size", "upload_download_ratio"]))
    them_code_block(doc, "7.3. train_model.py", lay_doan_code("train_model.py", ["train_test_split", "RandomForestClassifier", "accuracy_score", "confusion_matrix"]))
    them_code_block(doc, "7.4. classify_app.py", lay_doan_code("classify_app.py", ["load(", "predict", "classification_result", "app_mix_summary"]))
    them_code_block(doc, "7.5. deepseek_triage.py", lay_doan_code("deepseek_triage.py", ["DEEPSEEK_API_KEY", "_rule_based_triage", "unusual_mix_report", "_goi_deepseek"]))
    them_code_block(doc, "7.6. run_pipeline.py", lay_doan_code("run_pipeline.py", ["ThreadPoolExecutor", "branch_a", "branch_b", "classify_app.py"]))

    them_heading(doc, "III. ĐÁNH GIÁ KẾT QUẢ, KẾT LUẬN", 1)
    them_heading(doc, "1. Kết quả thực nghiệm", 2)
    metric_rows = [
        ["Model", metrics.get("model", "N/A")],
        ["Training rows", metrics.get("rows", "N/A")],
        ["Test rows", metrics.get("test_rows", "N/A")],
        ["Accuracy", f"{metrics.get('accuracy', 0):.4f}" if metrics else "N/A"],
        ["F1 macro", f"{metrics.get('f1_macro', 0):.4f}" if metrics else "N/A"],
        ["Số flow đã phân loại", classification.get("total_flows", "N/A")],
        ["Triage mode", unusual.get("triage_mode", "N/A")],
        ["Triage severity", unusual.get("severity", "N/A")],
    ]
    them_bang(doc, ["Chỉ số", "Giá trị"], metric_rows, [6.0, 7.0])
    mix_rows = [[app, count, app_mix.get("application_percentages", {}).get(app, 0)] for app, count in app_mix.get("application_counts", {}).items()]
    them_bang(doc, ["Application", "Count", "Percent"], mix_rows, [5.0, 4.0, 4.0])
    flags = unusual.get("flags", [])
    them_doan(doc, f"Kết quả triage: {unusual.get('summary', 'Không có summary.')}")
    for flag in flags:
        them_bullet(doc, str(flag))

    anh_confusion = THU_MUC_GOC / "results" / "confusion_matrix.png"
    if anh_confusion.exists():
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(anh_confusion), width=Inches(5.7))
        cap = doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = cap.add_run("Hình 1. Confusion matrix của mô hình Random Forest")
        dat_font_run(run, 12, False)

    them_heading(doc, "2. Ưu điểm, hạn chế và hướng phát triển", 2)
    them_doan(doc, "Ưu điểm của project là pipeline có cấu trúc rõ, có parallel seam thực thi bằng ThreadPoolExecutor, dùng raw dataset thật để tạo training_flows.csv, có fallback PCAP demo khi thiếu PCAP thật, đồng thời có rule-based fallback khi DeepSeek không khả dụng.")
    them_doan(doc, "Hạn chế là dữ liệu training hiện tại phục vụ demo nên chưa phản ánh đầy đủ tất cả môi trường mạng thật. Việc phân loại cũng chỉ dựa trên metadata thống kê, chưa kết hợp thêm TLS handshake metadata, DNS context hoặc thông tin endpoint.")
    them_doan(doc, "Hướng phát triển là bổ sung dataset thực tế lớn hơn, hỗ trợ nhiều port/protocol hơn, thêm feature từ TLS handshake, so sánh nhiều mô hình ML và triển khai dashboard theo dõi application mix theo thời gian.")
    them_doan(doc, "Kết luận: project đã đáp ứng mục tiêu Topic 08, gồm trích xuất TLS/HTTPS flow không giải mã payload, tính features, train Random Forest, classify application type, triage unusual application mixes và tạo báo cáo kết quả.")

    them_heading(doc, "IV. TÀI LIỆU HOẶC LINK THAM KHẢO", 1)
    for ref in [
        "Scikit-learn Random Forest documentation: https://scikit-learn.org/stable/modules/ensemble.html#forest",
        "Wireshark documentation: https://www.wireshark.org/docs/",
        "Scapy documentation: https://scapy.readthedocs.io/",
        "CIC VPN-nonVPN dataset references for encrypted traffic classification.",
        "TLS/HTTPS traffic analysis references from network security literature.",
        "DeepSeek API documentation: https://api-docs.deepseek.com/",
    ]:
        them_bullet(doc, ref)

    # Final safety check before save: document text must not include Windows local paths.
    tat_ca_text = "\n".join(p.text for p in doc.paragraphs)
    if re.search(r"[A-Za-z]:\\|C:/|D:/|Users\\|Downloads\\|skills\\skills", tat_ca_text):
        raise ValueError("Bao cao co chua path Windows local. Hay loai bo truoc khi save.")

    doc.save(DUONG_DAN_DOCX)
    print("report/BaoCao_FinalProject_Topic08_EncryptedTrafficAppClassifier.docx")
    return DUONG_DAN_DOCX


if __name__ == "__main__":
    tao_bao_cao()

