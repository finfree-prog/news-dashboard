#!/usr/bin/env python3
"""News dashboard HTML with RSS feed aggregation."""
HTML = '''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>News Dashboard</title>
<style>
  body { font-family: Arial, sans-serif; background: #0b1a2b; color: #e0e7ff; margin: 0; padding: 20px; }
  h1 { text-align: center; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 12px; max-width: 1000px; margin: 20px auto; }
  .card { background: #1a2744; border-radius: 8px; padding: 14px; box-shadow: 0 2px 4px rgba(0,0,0,0.3); }
  .card h3 { font-size: 1rem; margin: 0 0 4px; color: #60a5fa; }
  .card .src { font-size: 0.75rem; color: #94a3b8; margin-bottom: 4px; }
  .card .time { font-size: 0.7rem; color: #64748b; margin-top: 4px; }
  .card a { color: #93c5fd; text-decoration: none; font-size: 0.9rem; }
  .card a:hover { text-decoration: underline; }
  .updated { text-align: center; color: #64748b; margin-top: 20px; font-size: 0.85rem; }
</style>
</head>
<body>
<h1>News Dashboard</h1>
<div class="grid" id="grid">Loading...</div>
<div class="updated" id="u"></div>
<script>
async function load() {
  try {
    const r = await fetch('/api/news', {
      headers: {'Authorization': 'Basic ' + btoa('admin:stockdash2026!')}
    });
    const d = await r.json();
    const g = document.getElementById('grid');
    g.innerHTML = '';
    d.items.forEach(i => {
      const c = document.createElement('div');
      c.className = 'card';
      c.innerHTML = `
        <h3>${i.title}</h3>
        <div class="src">${i.source}</div>
        <a href="${i.link}" target="_blank">Read more →</a>
        <div class="time">${i.published || 'N/A'}</div>`;
      g.appendChild(c);
    });
    document.getElementById('u').textContent = 'Updated: ' + new Date().toLocaleString();
  } catch(e) {
    document.getElementById('grid').textContent = 'Error loading news: ' + e;
  }
}
load();
setInterval(load, 120000);
</script>
</body>
</html>
'''
print(HTML)
