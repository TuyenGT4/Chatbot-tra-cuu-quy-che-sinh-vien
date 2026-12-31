"""Model chính và chuỗi provider đang cấu hình, dùng chung cho các script đánh giá gọi LLM."""
from __future__ import annotations

from pathlib import Path

from rag.config import parse_provider_chain


def configured_chain(settings) -> list[str]:
    """Tên provider theo thứ tự gọi, tầng đầu là model chính: LLM_PROVIDER_CHAIN nếu có, không thì theo cấu hình cũ."""
    chain = parse_provider_chain(getattr(settings, "llm_provider_chain", ""))
    if chain:
        return [f"{kind}:{model}" for kind, model in chain]
    names = [f"gemini:{settings.gemini_model}"]
    if settings.llm_fallback_provider == "gemini" and settings.gemini_fallback_model != settings.gemini_model:
        names.append(f"gemini:{settings.gemini_fallback_model}")
    elif settings.llm_fallback_provider == "openai_compat" and settings.fallback_api_key:
        names.append(f"openai_compat:{settings.fallback_model}")
    return names


def keep_other_model_results(path: str | Path, default: str, marker: str, option: str) -> None:
    """Chặn ghi đè file kết quả mặc định khi nó là số đo của model khác (`marker` = dấu hiệu của model chính hiện tại)."""
    p = Path(path)
    if p.resolve() == Path(default).resolve() and p.exists() and marker not in p.read_text(encoding="utf-8"):
        raise SystemExit(f"{default} là kết quả của model khác model chính đang cấu hình; dùng {option} để ghi ra file riêng.")
