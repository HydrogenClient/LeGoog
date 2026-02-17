from flask import Flask, request, render_template_string, url_for
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from duckduckgo_search import DDGS
import itertools
import os
import random

app = Flask(__name__)
limiter = Limiter(get_remote_address, app=app, storage_uri="memory://")

# List of real browser names to trick bot detectors
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36"
]

HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>LeGoog Search</title>
    <style>
        :root { --bg: #ffffff; --text: #202124; --border: #dfe1e5; --link: #1a0dab; --tab-act: #1a73e8; }
        [data-theme="dark"] { --bg: #202124; --text: #e8eaed; --border: #3c4043; --link: #8ab4f8; --tab-act: #8ab4f8; }
        body { font-family: 'Segoe UI', Arial, sans-serif; margin: 0; background: var(--bg); color: var(--text); }
        .home-view { display: flex; flex-direction: column; align-items: center; justify-content: center; height: 100vh; }
        .results-header { padding: 20px 20px 0 20px; border-bottom: 1px solid var(--border); position: sticky; top: 0; background: var(--bg); z-index: 10; }
        .header-main { display: flex; align-items: center; margin-bottom: 15px; }
        .tabs { display: flex; gap: 20px; margin-left: 170px; font-size: 14px; color: #70757a; }
        .tab { padding-bottom: 10px; cursor: pointer; border-bottom: 3px solid transparent; text-decoration: none; color: inherit; }
        .tab.active { color: var(--tab-act); border-bottom-color: var(--tab-act); font-weight: bold; }
        .logo-main { width: 500px; max-width: 90%; margin-bottom: 30px; }
        .logo-small { width: 150px; margin-right: 20px; }
        .search-form { width: 100%; max-width: 600px; display: flex; gap: 10px; }
        .search-input { flex-grow: 1; padding: 12px 25px; border-radius: 24px; border: 1px solid var(--border); font-size: 16px; background: var(--bg); color: var(--text); outline: none; }
        #search-btn { padding: 10px 25px; border-radius: 24px; border: 1px solid var(--border); background: #f8f9fa; cursor: pointer; font-weight: bold; }
        #search-btn:disabled { opacity: 0.5; cursor: not-allowed; }
        .container { max-width: 800px; margin: 20px 170px; min-height: 80vh; }
        .result-card { margin-bottom: 25px; }
        .result-title { font-size: 20px; color: var(--link); text-decoration: none; }
        .img-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(180px, 1fr)); gap: 15px; }
        .img-card img { width: 100%; height: 150px; object-fit: cover; border-radius: 8px; }
        footer { text-align: center; padding: 40px; font-size: 12px; color: #70757a; border-top: 1px solid var(--border); }
        .theme-btn { position: absolute; top: 20px; right: 20px; cursor: pointer; padding: 8px 15px; border-radius: 20px; border: 1px solid var(--border); background: var(--bg); color: var(--text); }
        @media (max-width: 800px) { .container, .tabs { margin-left: 20px; } }
    </style>
</head>
<body data-theme="light">
    <button class="theme-btn" onclick="toggleTheme()">🌓 Mode</button>

    {% if not query %}
    <div class="home-view">
        <img src="{{ url_for('static', filename='icon.png') }}" class="logo-main" alt="LeGoog">
        <form action="/search" method="POST" class="search-form" id="main-form">
            <input type="text" id="q-input" name="query" class="search-input" placeholder="Search LeGoog..." required autofocus>
            <input type="hidden" name="search_type" value="web">
            <button type="submit" id="search-btn">Search</button>
        </form>
    </div>
    {% else %}
    <header class="results-header">
        <div class="header-main">
            <a href="/"><img src="{{ url_for('static', filename='icon.png') }}" class="logo-small" alt="LeGoog"></a>
            <form action="/search" method="POST" class="search-form" id="main-form">
                <input type="text" id="q-input" name="query" class="search-input" value="{{ query }}">
                <input type="hidden" name="search_type" id="search_type" value="{{ s_type }}">
                <button type="submit" id="search-btn">Search</button>
            </form>
        </div>
        <div class="tabs">
            <a href="#" onclick="changeType('web')" class="tab {% if s_type == 'web' %}active{% endif %}">🌐 All</a>
            <a href="#" onclick="changeType('images')" class="tab {% if s_type == 'images' %}active{% endif %}">🖼️ Images</a>
            <a href="#" onclick="changeType('news')" class="tab {% if s_type == 'news' %}active{% endif %}">📰 News</a>
        </div>
    </header>

    <div class="container">
        {% if error_msg %}
            <div style="background: #fff0f0; padding: 20px; border-radius: 8px; border: 1px solid #ffcccc; color: #d93025;">
                <b>Bruh Moment:</b> {{ error_msg }}
            </div>
        {% elif s_type == 'images' %}
            <div class="img-grid">
                {% for r in results %}
                    <div class="img-card"><a href="{{ r.url }}" target="_blank"><img src="{{ r.image }}" alt="Result"></a></div>
                {% endfor %}
            </div>
        {% else %}
            {% for r in results %}
            <div class="result-card">
                <a href="{{ r.href or r.url }}" class="result-title" target="_blank">{{ r.title }}</a>
                <p style="margin:5px 0; font-size:14px; color:#4d5156;">{{ r.body or r.excerpt }}</p>
            </div>
            {% endfor %}
        {% endif %}
    </div>
    {% endif %}

    <script>
        const btn = document.getElementById('search-btn');
        const form = document.getElementById('main-form');
        const COOLDOWN = 15000;

        window.onload = function() {
            const last = localStorage.getItem('legoog_time');
            if (last) {
                const diff = Date.now() - parseInt(last);
                if (diff < COOLDOWN) startTimer(Math.ceil((COOLDOWN - diff) / 1000));
            }
        };

        function startTimer(s) {
            btn.disabled = true;
            let t = s;
            btn.innerText = t + "s...";
            const itv = setInterval(() => {
                t--; btn.innerText = t + "s...";
                if (t <= 0) { clearInterval(itv); btn.disabled = false; btn.innerText = "Search"; }
            }, 1000);
        }

        form.addEventListener('submit', () => localStorage.setItem('legoog_time', Date.now().toString()));
        
        function changeType(t) {
            if (btn.disabled) return;
            document.getElementById('search_type').value = t;
            form.submit();
        }

        function toggleTheme() {
            const b = document.body;
            b.setAttribute('data-theme', b.getAttribute('data-theme') === 'dark' ? 'light' : 'dark');
        }
    </script>
</body>
</html>
'''

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/search', methods=['POST'])
@limiter.limit("1 per 15 seconds")
def search():
    query = request.form.get('query')
    s_type = request.form.get('search_type', 'web')
    results = []
    error_msg = None
    
    # Randomize User-Agent to prevent blocks
    ua = random.choice(USER_AGENTS)
    
    try:
        with DDGS(headers={"User-Agent": ua}) as ddgs:
            if s_type == 'images':
                results = list(itertools.islice(ddgs.images(query), 12))
            elif s_type == 'news':
                results = list(itertools.islice(ddgs.news(query), 15))
            else:
                # Try API first, if empty, try LITE
                results = list(itertools.islice(ddgs.text(query, backend='api'), 15))
                if not results:
                    results = list(itertools.islice(ddgs.text(query, backend='lite'), 15))
        
        if not results:
            error_msg = "DuckDuckGo returned zero results. Your IP might be temporarily throttled. Try again in a bit!"
            
    except Exception as e:
        error_msg = f"Connection failed: {str(e)}"

    return render_template_string(HTML_TEMPLATE, results=results, query=query, s_type=s_type, error_msg=error_msg)

if __name__ == '__main__':
    app.run(debug=True)