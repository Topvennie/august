import html

from aiohttp import web


def page(
    title: str, message: str, *, status: int = 200, extra_html: str = ""
) -> web.Response:
    body = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>August</title>
<style>
body {{
  margin: 0;
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  background: #f4f5f7;
  color: #1f2328;
}}
main {{
  max-width: 28rem;
  margin: 1rem;
  padding: 2rem;
  border-radius: 12px;
  background: #fff;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  text-align: center;
}}
h1 {{ font-size: 1.4rem; margin: 0 0 0.75rem; }}
p {{ line-height: 1.5; margin: 0; }}
button {{
  margin-top: 1.5rem;
  padding: 0.6rem 1.4rem;
  border: 0;
  border-radius: 8px;
  background: #c95f45;
  color: #fff;
  font: inherit;
  cursor: pointer;
}}
</style>
</head>
<body>
<main>
<h1>{html.escape(title)}</h1>
<p>{html.escape(message)}</p>
{extra_html}
</main>
</body>
</html>
"""
    return web.Response(text=body, status=status, content_type="text/html")
