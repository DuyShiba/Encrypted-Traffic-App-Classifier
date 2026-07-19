from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

from common_utils import THU_MUC_KET_QUA, THU_MUC_TRIAGE, cau_hinh_log, doc_json, ghi_json, tao_thu_muc_can_thiet


THU_MUC_SCRIPT = Path(__file__).resolve().parent


def _nap_file_env() -> None:
    """Nap scripts/.env neu co, khong ghi de bien moi truong da ton tai."""
    for duong_dan_env in [THU_MUC_SCRIPT / ".env", THU_MUC_SCRIPT.parent / ".env"]:
        if not duong_dan_env.exists():
            continue
        for dong in duong_dan_env.read_text(encoding="utf-8", errors="ignore").splitlines():
            dong = dong.strip()
            if not dong or dong.startswith("#") or "=" not in dong:
                continue
            ten_bien, gia_tri = dong.split("=", 1)
            ten_bien = ten_bien.strip().lstrip("\ufeff")
            gia_tri = gia_tri.strip().strip('"').strip("'")
            if ten_bien and gia_tri and ten_bien not in os.environ:
                os.environ[ten_bien] = gia_tri


def _tach_json_tu_text(noi_dung: str) -> dict | None:
    noi_dung = noi_dung.strip()
    noi_dung = re.sub(r"^```(?:json)?\s*", "", noi_dung)
    noi_dung = re.sub(r"\s*```$", "", noi_dung)
    try:
        return json.loads(noi_dung)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", noi_dung, flags=re.S)
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                return None
    return None


def _rut_gon_loi_api(noi_dung_loi: str) -> str:
    if "Authentication Fails" in noi_dung_loi or "authentication_error" in noi_dung_loi:
        return "DeepSeek authentication failed. Kiểm tra lại DEEPSEEK_API_KEY trong scripts/.env."
    if "insufficient" in noi_dung_loi.lower() or "quota" in noi_dung_loi.lower():
        return "DeepSeek quota hoặc billing không khả dụng."
    return noi_dung_loi[:180]


def _lay_deepseek_key() -> str:
    return os.getenv("DEEPSEEK_API_KEY", "").strip()


def _rule_based_triage(app_mix: dict, classification: dict, ly_do: str = "") -> dict:
    phan_tram = app_mix.get("application_percentages", {})
    flags = []
    severity = "low"
    if app_mix.get("total_flows", 0) < 3:
        flags.append("Số flow quá ít, kết quả mix ứng dụng có độ tin cậy thấp.")
        severity = "medium"
    if phan_tram.get("FILE_TRANSFER", 0) >= 45:
        flags.append("FILE_TRANSFER chiếm tỷ lệ cao, cần kiểm tra khả năng truyền dữ liệu bất thường.")
        severity = "high"
    if phan_tram.get("VPN", 0) >= 40:
        flags.append("VPN chiếm tỷ lệ cao, có thể che giấu ứng dụng thật phía sau kênh mã hóa.")
        severity = "medium" if severity != "high" else severity
    if phan_tram.get("STREAMING", 0) >= 55 and phan_tram.get("VOIP", 0) >= 20:
        flags.append("STREAMING và VOIP cùng cao, có thể là host multimedia hoặc traffic mix không điển hình.")
        severity = "medium" if severity != "high" else severity
    if not flags:
        flags.append("Không phát hiện application mix bất thường theo rule-based baseline.")
    summary = "DeepSeek không khả dụng hoặc gọi DeepSeek thất bại, hệ thống dùng rule-based triage."
    if ly_do:
        summary += f" Lý do: {ly_do}"
    return {
        "triage_mode": "rule_based_fallback",
        "provider": "rule_based",
        "provider_attempted": "deepseek",
        "provider_error": ly_do,
        "severity": severity,
        "summary": summary,
        "flags": flags,
        "reviewed_total_flows": classification.get("total_flows", 0),
        "app_mix": app_mix,
    }


def _goi_deepseek(prompt: str) -> tuple[dict | None, str]:
    api_key = _lay_deepseek_key()
    if not api_key:
        return None, "Không có DEEPSEEK_API_KEY."

    ten_model = os.getenv("DEEPSEEK_TRIAGE_MODEL", "deepseek-chat").strip() or "deepseek-chat"
    endpoint = os.getenv("DEEPSEEK_API_BASE", "https://api.deepseek.com/chat/completions").strip()
    payload = {
        "model": ten_model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "Bạn là trợ lý triage an ninh mạng. "
                    "Chỉ trả về JSON hợp lệ với các key: triage_mode, severity, summary, flags. "
                    f"triage_mode nên là deepseek_{ten_model}."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.2,
        "response_format": {"type": "json_object"},
    }
    request = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            data = json.loads(response.read().decode("utf-8"))
        noi_dung = data.get("choices", [{}])[0].get("message", {}).get("content", "{}")
        ket_qua = _tach_json_tu_text(noi_dung)
        if not ket_qua:
            return None, "DeepSeek trả về nội dung không parse được JSON."
        ket_qua["triage_mode"] = ket_qua.get("triage_mode", f"deepseek_{ten_model}")
        ket_qua["provider"] = "deepseek"
        ket_qua["deepseek_model"] = ten_model
        return ket_qua, ""
    except urllib.error.HTTPError as loi:
        noi_dung_loi = loi.read().decode("utf-8", errors="replace")
        return None, f"DeepSeek HTTP {loi.code}: {_rut_gon_loi_api(noi_dung_loi)}"
    except Exception as loi:
        return None, f"DeepSeek error: {type(loi).__name__}"


def triage_unusual_mix() -> Path:
    _nap_file_env()
    logger = cau_hinh_log("deepseek_triage")
    tao_thu_muc_can_thiet()
    app_mix = doc_json(THU_MUC_KET_QUA / "app_mix_summary.json")
    classification = doc_json(THU_MUC_TRIAGE / "classification_result.json")

    prompt = (
        "Phân tích application mix của encrypted traffic. "
        "Hãy flag các mix bất thường như file transfer cao, VPN cao, exfiltration tiềm nghi, "
        "hoặc dominant class không kỳ vọng. "
        "Trả về JSON với triage_mode, severity, summary, flags.\n\n"
        f"app_mix_summary={json.dumps(app_mix, ensure_ascii=False)}\n"
        f"classification_result_sample={json.dumps(classification.get('sample_predictions', []), ensure_ascii=False)}"
    )

    ket_qua_model, loi_model = _goi_deepseek(prompt)
    if ket_qua_model:
        ket_qua = {
            "triage_mode": ket_qua_model.get("triage_mode", "deepseek"),
            "provider": "deepseek",
            "deepseek_model": ket_qua_model.get("deepseek_model", os.getenv("DEEPSEEK_TRIAGE_MODEL", "deepseek-chat")),
            "severity": ket_qua_model.get("severity", "unknown"),
            "summary": ket_qua_model.get("summary", ""),
            "flags": ket_qua_model.get("flags", []),
            "reviewed_total_flows": classification.get("total_flows", 0),
            "app_mix": app_mix,
            "prompt_used": prompt,
        }
        logger.info("Da triage unusual mix bang DeepSeek.")
    else:
        ket_qua = _rule_based_triage(app_mix, classification, loi_model)
        ket_qua["prompt_used"] = prompt
        logger.info("Da triage unusual mix bang rule-based fallback: %s", loi_model)

    duong_dan_ra = THU_MUC_TRIAGE / "unusual_mix_report.json"
    ghi_json(duong_dan_ra, ket_qua)
    return duong_dan_ra


if __name__ == "__main__":
    triage_unusual_mix()
