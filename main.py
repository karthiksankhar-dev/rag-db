# main.py - Final version with robust table streaming
from fastapi import FastAPI, Query
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
import mysql.connector
from mysql.connector import Error
import asyncio

app = FastAPI(title="Supermarket Customer Analytics")

# --- Database Configuration (same as before) ---
DB_CONFIG = {
    'host': 'localhost',
    'database': 'supermarket_db',
    'user': 'root',
    'password': 'asdf1234'
}

def get_db_connection():
    try:
        return mysql.connector.connect(**DB_CONFIG)
    except Error as e:
        print(f"Database connection error: {e}")
        return None

# --- Formatting Helpers (same as before) ---
def fmt_money(x) -> str:
    try:
        return f"₹{float(x):.2f}"
    except Exception:
        return "₹0.00"

def fmt_float(x, decimals=1) -> str:
    try:
        return f"{float(x):.{decimals}f}"
    except Exception:
        return f"{0:.{decimals}f}"

# --- Frontend HTML and JavaScript (No changes needed) ---
@app.get("/", response_class=HTMLResponse)
async def home():
    # The HTML/JS is unchanged. Omitted for brevity.
    html_content = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Supermarket Customer Analytics</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 20px; background-color: #f5f5f5; }
            .container { max-width: 1000px; margin: 0 auto; background: white; padding: 20px; border-radius: 10px; box-shadow: 0 0 15px rgba(0,0,0,0.05); }
            input[type="text"] { padding: 12px; width: 350px; margin: 10px 0; border: 2px solid #ddd; border-radius: 5px; font-size: 16px; }
            input[type="submit"] { padding: 12px 25px; background: linear-gradient(45deg, #4CAF50, #45a049); color: white; border: none; border-radius: 5px; cursor: pointer; font-size: 16px; }
            input[type="submit"]:hover { background: linear-gradient(45deg, #45a049, #4CAF50); }
            input[type="submit"]:disabled { background: #ccc; cursor: not-allowed; }
            .header { text-align: center; color: #333; margin-bottom: 30px; }
            #results-container { margin-top: 30px; border: 1px solid #eee; padding: 20px; border-radius: 8px; background: #fafafa; min-height: 100px; }
            .autocomplete-wrapper { position: relative; display: inline-block; }
            .autocomplete-list { position: absolute; top: 100%; left: 0; width: 350px; max-height: 240px; overflow-y: auto; background: #fff; border: 1px solid #ddd; border-top: none; border-radius: 0 0 6px 6px; box-shadow: 0 4px 12px rgba(0,0,0,0.08); z-index: 1000; }
            .autocomplete-item { padding: 10px 12px; cursor: pointer; }
            .autocomplete-item:hover, .autocomplete-item.active { background-color: #f0f7ff; }
            .no-suggestions { padding: 10px 12px; color: #888; }
            .customer-header { background: linear-gradient(45deg, #2196F3, #21CBF3); color: white; padding: 20px; border-radius: 8px; margin-bottom: 20px; }
            .analytics-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; margin: 20px 0; }
            .stat-card { background: #f8f9fa; padding: 20px; border-radius: 8px; text-align: center; border-left: 4px solid #4CAF50; }
            table { width: 100%; border-collapse: collapse; margin: 20px 0; }
            th, td { padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }
            th { background-color: #4CAF50; color: white; }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header"><h1>🛒 Supermarket Customer Analytics</h1><h3>Search Customer Purchase History & Analytics</h3></div>
            <form id="search-form" autocomplete="off"><div style="text-align: center;"><div class="autocomplete-wrapper"><input type="text" id="name-input" name="name" placeholder="Enter customer name..." required><div id="autocomplete-list" class="autocomplete-list" style="display:none;"></div></div><br><input type="submit" id="submit-btn" value="🔍 Generate Analysis"></div></form>
            <div id="results-container"><p style="color: #777; text-align:center;">Customer analysis will appear here...</p></div>
        </div>
        <script>
            (function() {
                const input = document.getElementById('name-input');
                const list = document.getElementById('autocomplete-list');
                const form = document.getElementById('search-form');
                const submitBtn = document.getElementById('submit-btn');
                const resultsContainer = document.getElementById('results-container');
                let controller = null;
                let items = [];
                let activeIndex = -1;
                const DEBOUNCE_MS = 250;
                function debounce(fn, delay) { let t = null; return function(...args) { clearTimeout(t); t = setTimeout(() => fn.apply(this, args), delay); } }
                function hideList() { list.style.display = 'none'; list.innerHTML = ''; items = []; activeIndex = -1; }
                function renderList(suggestions) {
                    if (!suggestions || suggestions.length === 0) { list.innerHTML = '<div class="no-suggestions">No suggestions</div>'; list.style.display = 'block'; return; }
                    items = suggestions; activeIndex = -1;
                    list.innerHTML = suggestions.map((s, i) => `<div class="autocomplete-item" data-index="${i}">${s.replace(/[&<>"']/g, m => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[m])}</div>`).join('');
                    list.style.display = 'block';
                }
                async function fetchSuggestions(q) {
                    if (!q || q.trim().length < 2) { hideList(); return; }
                    if (controller) controller.abort();
                    controller = new AbortController();
                    try {
                        const res = await fetch(`/autocomplete?q=${encodeURIComponent(q)}`, { signal: controller.signal });
                        if (!res.ok) throw new Error(`HTTP ${res.status}`);
                        const data = await res.json();
                        if (input.value === q) { renderList(data.suggestions || []); }
                    } catch (e) {
                        if (e.name !== 'AbortError') { hideList(); }
                    }
                }
                const debouncedFetch = debounce(fetchSuggestions, DEBOUNCE_MS);
                input.addEventListener('input', (e) => debouncedFetch(e.target.value));
                document.addEventListener('click', (e) => { if (!e.target.closest('.autocomplete-wrapper')) hideList(); });
                form.addEventListener('submit', async (e) => {
                    e.preventDefault();
                    const customerName = input.value.trim();
                    if (!customerName) return;
                    hideList();
                    submitBtn.disabled = true;
                    submitBtn.value = "Generating...";
                    resultsContainer.innerHTML = '<p style="color: #555; text-align:center;">Analysing customer data... 🤖</p>';
                    try {
                        const response = await fetch(`/stream-search?name=${encodeURIComponent(customerName)}`);
                        if (!response.body) throw new Error("Streaming not supported.");
                        resultsContainer.innerHTML = '';
                        const reader = response.body.getReader();
                        const decoder = new TextDecoder();
                        while (true) {
                            const { done, value } = await reader.read();
                            if (done) break;
                            const chunk = decoder.decode(value, { stream: true });
                            resultsContainer.innerHTML += chunk;
                            resultsContainer.scrollTop = resultsContainer.scrollHeight;
                        }
                    } catch (error) {
                        console.error("Streaming failed:", error);
                        resultsContainer.innerHTML = `<p style="color: red; text-align:center;">Error generating analysis. Please try again.</p>`;
                    } finally {
                        submitBtn.disabled = false;
                        submitBtn.value = "🔍 Generate Analysis";
                    }
                });
                list.addEventListener('mousedown', (e) => { const item = e.target.closest('.autocomplete-item'); if (!item) return; const idx = parseInt(item.getAttribute('data-index'), 10); if (!isNaN(idx) && items[idx]) { input.value = items[idx]; hideList(); form.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true })); } });
            })();
        </script>
    </body>
    </html>
    """
    return HTMLResponse(html_content)

@app.get("/autocomplete", response_class=JSONResponse)
async def autocomplete(q: str = Query(..., min_length=1, max_length=100)):
    # This endpoint is unchanged
    connection = get_db_connection()
    if not connection: return JSONResponse({"suggestions": []})
    try:
        cursor = connection.cursor()
        cursor.execute("SELECT DISTINCT customer_names FROM supermarket_data WHERE customer_names LIKE %s ORDER BY customer_names ASC LIMIT 10", (f"%{q}%",))
        suggestions = [r[0] for r in cursor.fetchall() if r and r[0]]
        return JSONResponse({"suggestions": suggestions})
    except Error: return JSONResponse({"suggestions": []})
    finally:
        if connection.is_connected(): connection.close()

# --- CORRECTED: Streaming Search Endpoint with Whole Table Generation ---
@app.get("/stream-search", response_class=StreamingResponse)
async def stream_search_customer(name: str):
    async def generate_response():
        connection = get_db_connection()
        if not connection:
            yield """<h3 style="color:red;">Database connection failed!</h3>"""
            return

        cursor = None
        try:
            cursor = connection.cursor(dictionary=True)
            query = "SELECT * FROM supermarket_data WHERE customer_names LIKE %s ORDER BY date DESC, time DESC"
            cursor.execute(query, (f"%{name}%",))
            results = cursor.fetchall()

            if not results:
                yield f"""<div style="text-align: center;"><h3 style="color: red;">❌ No purchase history found for '{name}'</h3></div>"""
                return

            # --- Calculate Analytics (same as before) ---
            total_purchases = len(results)
            total_amount = sum(float(r["total"] or 0) for r in results)
            ratings = [float(r["rating"]) for r in results if r["rating"] is not None]
            avg_rating = (sum(ratings) / len(ratings)) if ratings else 0.0
            unique_branches = len({r["branch"] for r in results if r["branch"]})
            customer_info = results[0]

            # --- Stream Part 1: Customer Profile (unchanged) ---
            yield f"<h3>Analysis for: {customer_info.get('customer_names','')}</h3>"
            await asyncio.sleep(0.1)
            yield f"""
            <div class="customer-header">
                <h2>👤 Customer Profile</h2>
                <p><strong>📞 Phone:</strong> {customer_info.get('phone_numbers','')} | 
                   <strong>📍 City:</strong> {customer_info.get('city','')} | 
                   <strong>👥 Type:</strong> {customer_info.get('customer_type','')} | 
                   <strong>⚧ Gender:</strong> {customer_info.get('gender','')}</p>
            </div>
            """
            await asyncio.sleep(0.1)

            # --- Stream Part 2: Analytics Cards (unchanged) ---
            yield "<h3>Key Metrics:</h3>"
            await asyncio.sleep(0.1)
            yield f"""
            <div class="analytics-grid">
                <div class="stat-card"><h4>Total Purchases</h4><h2 style="color: #4CAF50;">{total_purchases}</h2></div>
                <div class="stat-card"><h4>Total Spent</h4><h2 style="color: #2196F3;">{fmt_money(total_amount)}</h2></div>
                <div class="stat-card"><h4>Average Rating</h4><h2 style="color: #FF9800;">{fmt_float(avg_rating, 1)}⭐</h2></div>
                <div class="stat-card"><h4>Branches Visited</h4><h2 style="color: #9C27B0;">{unique_branches}</h2></div>
            </div>
            """
            await asyncio.sleep(0.2)
            
            # --- MODIFIED: Build the entire table before yielding ---
            yield "<h3>Purchase History:</h3>"
            await asyncio.sleep(0.1)
            
            table_rows = []
            for r in results:
                unit_price = fmt_money(r.get("unit_price"))
                total_val = fmt_money(r.get("total"))
                rating_val = r.get("rating")
                rating_txt = f"{fmt_float(rating_val,1)}⭐" if rating_val is not None else "—"
                table_rows.append(f"""
                    <tr>
                        <td>{r.get('customer_names','')}</td><td>{r.get('invoice_id','')}</td>
                        <td>{r.get('product_line','')}</td><td>{r.get('branch','')}</td>
                        <td>{r.get('quantity','')}</td><td>{unit_price}</td>
                        <td><strong>{total_val}</strong></td><td>{r.get('date','')}</td>
                        <td>{r.get('payment','')}</td><td>{rating_txt}</td>
                    </tr>
                """)
            
            # Combine header, rows, and footer into one chunk
            full_table_html = f"""
            <table>
                <thead>
                    <tr>
                        <th>Customer_names</th><th>Invoice ID</th><th>Product Line</th><th>Branch</th>
                        <th>Quantity</th><th>Unit Price</th><th>Total</th><th>Date</th><th>Payment</th><th>Rating</th>
                    </tr>
                </thead>
                <tbody>
                    {''.join(table_rows)}
                </tbody>
            </table>
            """
            yield full_table_html

            # --- Stream Final Part: Completion Message ---
            await asyncio.sleep(0.3)
            yield """<h4 style="text-align:center; color: #4CAF50;">✅ Analysis Complete.</h4>"""

        except Error as e:
            yield f"""<h3 style="color:red;">Database error: {str(e)}</h3>"""
        finally:
            if cursor: cursor.close()
            if connection and connection.is_connected(): connection.close()

    return StreamingResponse(generate_response(), media_type="text/html")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
