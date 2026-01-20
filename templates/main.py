# main.py – run with: python main.py
import re, asyncio, mysql.connector, textwrap, time, threading, webbrowser
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, StreamingResponse, PlainTextResponse

# ── DB settings ───────────────────────────────────────────────────
DB = dict(host="localhost",
          database="supermarket_db",
          user="root",
          password="asdf1234")

def db_conn():
    return mysql.connector.connect(**DB)

def money(x):                           # ₹-format helper
    try:
        return f"₹{float(x):,.2f}"
    except Exception:
        return "₹0.00"

# ── name-extraction regexes ───────────────────────────────────────
PATS = [
    r"(?:details?|information)\s+(?:for|of)\s+([A-Za-z ]+)",
    r"give me (?:the )?details? of ([A-Za-z ]+)",
    r"show me (?:the )?details? of ([A-Za-z ]+)",
    r"info(?:rmation)?\s+(?:on|about)\s+([A-Za-z ]+)",
    r"about\s+([A-Za-z ]+)",
    r"who is\s+([A-Za-z ]+)",
]
def extract_name(txt: str) -> str | None:
    for p in PATS:
        m = re.search(p, txt, re.I)
        if m:
            return m.group(1).strip()
    return None

# ── FastAPI app ───────────────────────────────────────────────────
app = FastAPI()

# -------- HTML page ------------------------------------------------
PAGE = textwrap.dedent("""
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8"><title>Supermarket Chat</title>
<style>
body{font-family:Arial;background:#f7f7f9;display:flex;justify-content:center;padding:40px}
#chat{background:#fff;width:700px;border-radius:10px;padding:25px 30px;box-shadow:0 2px 8px rgba(0,0,0,.08)}
.msg{margin:15px 0}.me{text-align:right}.ai{text-align:left;color:#333}
.bub{display:inline-block;padding:10px 14px;border-radius:6px;max-width:90%}
.me .bub{background:#10a37f;color:#fff}.ai .bub{background:#ececec}
#prompt{width:100%;height:70px;padding:10px;border:1px solid #ccc;border-radius:6px;font-size:15px}
button{margin-top:10px;padding:10px 25px;background:#10a37f;color:#fff;border:none;border-radius:6px;cursor:pointer}
button:hover{background:#0e8d6c}
table{border-collapse:collapse;font-size:14px;margin-top:12px;width:100%}
th,td{border:1px solid #ddd;padding:6px 8px;text-align:left}
th{background:#fafafa}
</style>
</head>
<body>
<div id="chat">
  <h2>🛒 Supermarket Chat</h2>
  <div id="history"></div>
  <textarea id="prompt" placeholder="Ask: give me the details of Iyer"></textarea>
  <button id="send">Send</button>
</div>

<script>
const hist  = document.getElementById('history');
const box   = document.getElementById('prompt');
const send  = document.getElementById('send');

function add(text, who){
  const wrap = document.createElement('div');
  wrap.className = 'msg '+who;
  const bub  = document.createElement('div');
  bub.className = 'bub';
  bub.innerHTML = text;
  wrap.appendChild(bub);
  hist.appendChild(wrap);
  hist.scrollTop = hist.scrollHeight;
  return bub;
}

function chat(){
  const prompt = box.value.trim();
  if (!prompt) return;
  box.value = '';
  add(prompt,'me');
  const aiBub = add('','ai');

  // open SSE stream
  const es = new EventSource(`/api/chat?prompt=${encodeURIComponent(prompt)}`);
  es.onmessage = e =>{
      aiBub.innerHTML += e.data;           // chunks are already HTML
      hist.scrollTop  = hist.scrollHeight;
  };
  es.onerror = ()=> es.close();            // stop on error/EOF
}

send.addEventListener('click',chat);
box.addEventListener('keydown',
   e=>{ if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();chat();}});
</script>

</body></html>
""")

@app.get("/", response_class=HTMLResponse)
async def root():
    return PAGE

# -------- helper: HTML narrative ----------------------------------
async def narrative(name: str, rows: list):
    if not rows:
        yield f"<p>No purchase history found for <b>{name}</b>.</p>"
        return

    total = sum(float(r['total'] or 0) for r in rows)
    yield (f"<h3>Summary for <b>{name}</b></h3>"
           f"<p>{len(rows)} purchases • Total spend <b>{money(total)}</b></p>")
    await asyncio.sleep(0.3)

    yield ("<table><thead><tr>"
           "<th>Invoice</th><th>Product</th><th>Qty</th>"
           "<th>Total</th><th>Date</th></tr></thead><tbody>")
    for r in rows:
        yield (f"<tr><td>{r['invoice_id']}</td>"
               f"<td>{r['product_line']}</td>"
               f"<td>{r['quantity']}</td>"
               f"<td>{money(r['total'])}</td>"
               f"<td>{r['date']}</td></tr>")
        await asyncio.sleep(0.05)
    yield "</tbody></table>"

# -------- streaming endpoint --------------------------------------
@app.post("/api/chat")
async def api_chat(req: Request):
    try:
        prompt = (await req.json()).get("prompt","")
        name   = extract_name(prompt)
        if not name:
            return PlainTextResponse("No customer name detected.", status_code=400)

        with db_conn() as con:
            cur = con.cursor(dictionary=True)
            cur.execute(
                """
                SELECT invoice_id, product_line, branch, quantity,
                       unit_price, total,
                       DATE_FORMAT(date,'%d-%b-%Y') AS date,
                       payment, rating
                FROM   supermarket_data
                WHERE  LOWER(customer_names) LIKE LOWER(%s)
                ORDER  BY date DESC
                """,
                (f"%{name}%",)
            )
            rows = cur.fetchall()

        async def stream():
            async for chunk in narrative(name, rows):   # returns ready-to-render HTML
                yield f"{chunk}\n\n".encode()           # no “data: ”, already bytes

        return StreamingResponse(stream(), media_type="text/event-stream")

    except Exception as e:
        return PlainTextResponse(f"Server error: {e}", status_code=500)

# ── auto-open browser and run ─────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    threading.Thread(
        target=lambda:(time.sleep(1),webbrowser.open("http://127.0.0.1:8000")),
        daemon=True
    ).start()
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=False)
