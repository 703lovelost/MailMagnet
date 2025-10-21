from __future__ import annotations
import argparse
from mailmagnet import MailMagnet, GenerationConfig

"""CLI-обвязка для генерации письма и сохранения HTML."""
def main():
    """Парсит аргументы, запускает MailMagnet и сохраняет результат в mailmagnet_output.html."""
    parser = argparse.ArgumentParser(description="MailMagnet — генератор email HTML")
    parser.add_argument("--topic", required=True, help="Тема рассылки, например 'скидки'")
    parser.add_argument("--model", default="TinyLlama/TinyLlama-1.1B-Chat-v1.0", help="ID модели (distilgpt2 | gpt2 | TinyLlama/TinyLlama-1.1B-Chat-v1.0 | sberbank-ai/rugpt3small_based_on_gpt2 | ...)")
    parser.add_argument("--max-new-tokens", type=int, default=220)
    parser.add_argument("--temperature", type=float, default=0.85)
    parser.add_argument("--top-p", type=float, default=0.95)
    parser.add_argument("--repetition-penalty", type=float, default=1.05)
    parser.add_argument("--cta-text", default="Получить предложение")
    parser.add_argument("--cta-url", default="https://example.com")
    args = parser.parse_args()

    cfg = GenerationConfig(
        model_id=args.model,
        max_new_tokens=args.max_new_tokens,
        temperature=args.temperature,
        top_p=args.top_p,
        repetition_penalty=args.repetition_penalty,
    )
    mm = MailMagnet(model_id=args.model, gen_cfg=cfg)
    html = mm.generate_email_html(topic=args.topic, cta_text=args.cta_text, cta_url=args.cta_url)

    out_path = "mailmagnet_output.html"
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"HTML сохранён: {out_path}")

if __name__ == "__main__":
    main()
