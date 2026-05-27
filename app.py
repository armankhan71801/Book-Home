from flask import Flask, request, jsonify, render_template_string
import requests
import sys

import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

app = Flask(__name__)

# --- Premium OpenLibrary Glassmorphic UI ---
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Book Home | Open Library Edition</title>

    <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-8641077579326959"
     crossorigin="anonymous"></script>
     
    <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;800&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    
    <style>
        :root {
            --primary: #4f46e5; --bg: #f8fafc; --text: #0f172a;
            --card: #ffffff; --border: #e2e8f0; --accent: #10b981;
        }
        [data-theme="dark"] {
            --bg: #0f172a; --text: #f1f5f9;
            --card: #1e293b; --border: #334155;
        }
        * { box-sizing: border-box; font-family: 'Plus Jakarta Sans', sans-serif; margin: 0; padding: 0; }
        body { background: var(--bg); color: var(--text); min-height: 100vh; }
        
        nav { padding: 18px 8%; display: flex; justify-content: space-between; align-items: center; background: var(--card); border-bottom: 1px solid var(--border); }
        .logo { font-size: 1.8rem; font-weight: 800; color: var(--primary); text-decoration: none; }
        
        .hero { text-align: center; padding: 50px 20px; background: linear-gradient(135deg, rgba(79, 70, 229, 0.05) 0%, rgba(168, 85, 247, 0.05) 100%); }
        .search-container { max-width: 750px; margin: 25px auto; background: var(--card); padding: 8px; border-radius: 50px; display: flex; align-items: center; border: 1px solid var(--border); box-shadow: 0 20px 25px -5px rgba(0,0,0,0.05); }
        input { flex: 1; border: none; background: transparent; padding: 12px 25px; font-size: 16px; color: var(--text); outline: none; }
        
        .btn { background: var(--primary); color: white; border: none; padding: 12px 30px; border-radius: 50px; cursor: pointer; font-weight: 600; display: inline-flex; align-items: center; gap: 8px; }
        .theme-btn { background: transparent; color: var(--text); border: 1px solid var(--border); padding: 8px 18px; }

        .loader { display: none; width: 45px; height: 45px; border: 4px solid var(--border); border-top: 4px solid var(--primary); border-radius: 50%; animation: spin 0.7s linear infinite; margin: 30px auto; }
        @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }

        .section-title { padding: 0 8%; margin-top: 30px; font-size: 1.4rem; font-weight: 800; }
        .book-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 30px; padding: 20px 8% 60px 8%; }
        .book-card { background: var(--card); padding: 22px; border-radius: 24px; border: 1px solid var(--border); position: relative; display: flex; flex-direction: column; justify-content: space-between; text-align: center; }
        .book-card img { width: 100%; height: 280px; object-fit: cover; border-radius: 16px; margin-bottom: 15px; }
        .book-card h3 { font-size: 15px; font-weight: 700; margin-bottom: 8px; height: 42px; overflow: hidden; }
        .book-card p { font-size: 12px; color: #64748b; margin-bottom: 12px; }
        
        .access-badge { position: absolute; top: 32px; left: 32px; background: var(--accent); color: white; font-size: 11px; padding: 4px 12px; border-radius: 20px; font-weight: 700; }

        /* Full-Screen Interactive Reader Overlay */
        #reader-overlay { display: none; position: fixed; top: 0; left: 0; width: 100%; height: 100%; background: rgba(15, 23, 42, 0.95); z-index: 9999; backdrop-filter: blur(8px); }
        .reader-header { background: #1e293b; padding: 15px 4%; display: flex; justify-content: space-between; align-items: center; color: white; }
        .reader-frame-container { width: 100%; height: calc(100% - 70px); background: #525659; }
        iframe { width: 100%; height: 100%; border: none; }
        .close-btn { background: #f43f5e; padding: 8px 20px; }
        .tab-btn { background: #10b981; padding: 8px 20px; text-decoration: none; color: white; border-radius: 50px; font-weight: 600; font-size: 14px; }
    </style>
</head>
<body>

<nav>
    <a href="/" class="logo"><i class="fas fa-book-open"></i> BookHome Hub</a>
    <button class="btn theme-btn" onclick="toggleTheme()">Theme</button>
</nav>

<div class="hero">
    <h1>Universal Open-Access Digital Library</h1>
    <p style="color: #64748b; margin-top: 10px;">Search millions of real books from global open archives instantly.</p>
    <div class="search-container">
        <input type="text" id="search-input" placeholder="Search History, Python, Science, Fiction..." autocomplete="off">
        <button class="btn" onclick="performSearch()"><i class="fas fa-search"></i> Search</button>
    </div>
</div>

<div class="loader" id="loader"></div>
<h2 class="section-title" id="grid-title">Top Library Catalog</h2>
<div class="book-grid" id="book-grid"></div>

<div id="reader-overlay">
    <div class="reader-header">
        <h2 id="current-reading-title">Digital Reader</h2>
        <div style="display:flex; gap:10px; align-items:center;">
            <a id="external-link" href="#" target="_blank" class="tab-btn"><i class="fas fa-external-link-alt"></i> Open Full Tab</a>
            <button class="btn close-btn" onclick="closeReader()"><i class="fas fa-times"></i> Close</button>
        </div>
    </div>
    <div class="reader-frame-container">
        <iframe id="document-viewer" src=""></iframe>
    </div>
</div>

<script>
    function toggleTheme() {
        const next = document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
        document.documentElement.setAttribute('data-theme', next);
        localStorage.setItem('theme', next);
    }
    document.documentElement.setAttribute('data-theme', localStorage.getItem('theme') || 'light');

    // Load default popular books on startup
    window.addEventListener('DOMContentLoaded', () => {
        performDefaultLoad();
    });

    async function performDefaultLoad() {
        const grid = document.getElementById('book-grid');
        grid.innerHTML = '';
        try {
            const response = await fetch('/api/search?q=programming&limit=8');
            const books = await response.json();
            renderBooks(books);
        } catch (err) { console.error(err); }
    }

    async function performSearch() {
        const query = document.getElementById('search-input').value.trim();
        if (!query) return;

        const loader = document.getElementById('loader');
        const gridTitle = document.getElementById('grid-title');
        const grid = document.getElementById('book-grid');
        
        grid.innerHTML = '';
        loader.style.display = 'block';
        gridTitle.innerText = `Search Results for "${query}"`;

        try {
            const response = await fetch(`/api/search?q=${encodeURIComponent(query)}`);
            const books = await response.json();
            
            loader.style.display = 'none';
            if(books.length === 0) {
                grid.innerHTML = '<p style="grid-column:1/-1; text-align:center;">No match found in database. Try another keyword!</p>';
                return;
            }
            renderBooks(books);
        } catch (err) {
            loader.style.display = 'none';
            grid.innerHTML = '<p style="grid-column:1/-1; text-align:center; color:red;">Network Error. Try again.</p>';
        }
    }

    function renderBooks(books) {
        const grid = document.getElementById('book-grid');
        books.forEach(book => {
            const card = document.createElement('div');
            card.className = 'book-card';
            card.innerHTML = `
                <span class="access-badge">${book.access}</span>
                <img src="${book.cover}">
                <div>
                    <h3>${book.title}</h3>
                    <p>By ${book.author}</p>
                </div>
                <button class="btn" style="width:100%; justify-content:center; margin-top:10px;" onclick="openLibraryBook('${book.title}', '${book.read_url}')">
                    <i class="fas fa-book-reader"></i> Read Now
                </button>
            `;
            grid.appendChild(card);
        });
    }

    document.getElementById('search-input').addEventListener('keypress', (e) => {
        if(e.key === 'Enter') performSearch();
    });

    function openLibraryBook(title, url) {
        document.getElementById('current-reading-title').innerText = title;
        document.getElementById('external-link').href = url;
        const iframe = document.getElementById('document-viewer');
        iframe.src = url;
        document.getElementById('reader-overlay').style.display = 'block';
    }

    function closeReader() {
        document.getElementById('reader-overlay').style.display = 'none';
        document.getElementById('document-viewer').src = "";
    }
</script>

</body>
</html>
"""

@app.route('/')
def home():
    return render_template_string(HTML_TEMPLATE)

@app.route('/api/search')
def api_search():
    query = request.args.get('q', '').strip()
    limit = request.args.get('limit', '12')
    if not query:
        return jsonify([])
        
    # --- LIVE OPEN LIBRARY API CONNECTION ---
    open_library_url = f"https://openlibrary.org/search.json?q={query}&limit={limit}"
    
    try:
        r = requests.get(open_library_url, timeout=6, verify=False)
        if r.status_code == 200:
            docs = r.json().get('docs', [])
            parsed_books = []
            
            for doc in docs:
                title = doc.get('title', 'Unknown Title')
                
                # Format authors list safely
                authors_list = doc.get('author_name', ['Various Authors'])
                author = authors_list[0] if authors_list else 'Unknown Author'
                
                # Fetch medium high-res cover image from OpenLibrary CDN
                cover_id = doc.get('cover_i')
                if cover_id:
                    cover_url = f"https://covers.openlibrary.org/b/id/{cover_id}-M.jpg"
                else:
                    cover_url = "https://images.unsplash.com/photo-1543002588-bfa74002ed7e?w=400"
                
                # Setup Interactive Read URLs using Internet Archive embeds
                ia_ids = doc.get('ia', [])
                if ia_ids:
                    # If digital scanning token exists, embed the live readable copy
                    read_url = f"https://archive.org/embed/{ia_ids[0]}&beta=1"
                    access_type = "Full Text"
                else:
                    # Fallback to Open Library default direct preview layout
                    key = doc.get('key', '')
                    if key:
                        read_url = f"https://openlibrary.org{key}"
                    else:
                        read_url = f"https://openlibrary.org/search?q={query}"
                    access_type = "Preview"
                
                parsed_books.append({
                    "title": title,
                    "author": author,
                    "cover": cover_url,
                    "read_url": read_url,
                    "access": access_type
                })
                
            print(f"[DEBUG] Successfully loaded {len(parsed_books)} distinct books for query: '{query}'", file=sys.stderr)
            return jsonify(parsed_books)
            
    except Exception as e:
        print(f"[ERROR] Engine Failure: {e}", file=sys.stderr)
        
    return jsonify([])

if __name__ == '__main__':
    app.run(debug=True)
if __name__ == '__main__':
    import os
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)