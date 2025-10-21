HTML_TEMPLATE = """
<!doctype html>
<html lang=\"ru\">
  <head>
  <meta charset=\"utf-8\">
  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">
  <title>{subject}</title>
  <style>
  body {{ background:#f7f7fb; margin:0; padding:0; font-family:-apple-system,BlinkMacSystemFont,Segoe UI,Roboto,Helvetica,Arial,sans-serif; color:#1f2937; }}
  .container {{ max-width:640px; margin:0 auto; padding:24px 16px; }}
  .card {{ background:#ffffff; border-radius:16px; padding:28px; box-shadow:0 8px 24px rgba(0,0,0,0.06); }}
  h1 {{ font-size:22px; margin:0 0 12px; color:#111827; }}
  p {{ line-height:1.6; font-size:16px; margin:0 0 12px; }}
  .btn {{ display:inline-block; padding:12px 18px; border-radius:10px; text-decoration:none; background:#2563eb; color:#ffffff;   font-weight:600; }}
  .footer {{ font-size:12px; color:#6b7280; margin-top:16px; }}
  </style>
  </head>
  <body>
    <div class=\"container\">
      <div class=\"card\">
        <h1>{subject}</h1>
        {paragraphs}
        <p style=\"margin-top:16px\"><a href=\"{cta_url}\" class=\"btn\">{cta_text}</a></p>
        <div class=\"footer\">Письмо создано системой MailMagnet.</div>
      </div>
    </div>
  </body>
</html>
"""
