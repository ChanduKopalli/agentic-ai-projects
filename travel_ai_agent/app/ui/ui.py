"""
Simple chat UI (HTML + Tailwind) served by FastAPI.
"""
HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>AI Travel Planner</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=DM+Sans:ital,opsz,wght@0,9..40,400;0,9..40,600;1,9..40,400&family=Playfair+Display:wght@600&display=swap" rel="stylesheet">
  <style>
    body { font-family: 'DM Sans', system-ui, sans-serif; }
    .font-display { font-family: 'Playfair Display', serif; }
    .prose p { margin-bottom: 0.5rem; }
    .prose strong { color: #0f766e; }
  </style>
</head>
<body class="bg-stone-50 min-h-screen text-stone-800">
  <div class="max-w-2xl mx-auto px-4 py-8">
    <header class="mb-8">
      <h1 class="font-display text-3xl text-teal-800">AI Travel Planner</h1>
      <p class="text-stone-500 mt-1">Share your preferences and get personalized destination recommendations.</p>
    </header>

    <div id="chat" class="space-y-4 mb-6 min-h-[320px]">
      <div class="flex gap-3">
        <div class="w-8 h-8 rounded-full bg-teal-100 flex items-center justify-center flex-shrink-0 text-teal-600 font-semibold">AI</div>
        <div class="rounded-2xl rounded-tl-none bg-white border border-stone-200 px-4 py-3 shadow-sm max-w-[85%]">
          <p class="text-stone-700">Hi! I'm your travel assistant. Tell me where you're thinking of going, or your budget, dates, and style—I'll ask a few quick questions and then suggest 3–5 destinations with live weather and research.</p>
        </div>
      </div>
    </div>

    <form id="form" class="flex gap-2">
      <input
        type="text"
        id="input"
        placeholder="e.g. Beach trip in March, 2 people, $3000 budget..."
        class="flex-1 rounded-xl border border-stone-300 px-4 py-3 focus:ring-2 focus:ring-teal-500 focus:border-teal-500 outline-none"
        autocomplete="off"
      />
      <button
        type="submit"
        id="submit"
        class="rounded-xl bg-teal-600 text-white px-5 py-3 font-medium hover:bg-teal-700 focus:ring-2 focus:ring-teal-500 focus:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed"
      >
        Send
      </button>
    </form>
    <p class="text-sm text-stone-400 mt-2">Session: <span id="session-id">default</span></p>
  </div>

  <script>
    const chat = document.getElementById('chat');
    const form = document.getElementById('form');
    const input = document.getElementById('input');
    const submit = document.getElementById('submit');
    const sessionId = 'default';

    function appendMessage(role, text, recommendations = null) {
      const isUser = role === 'user';
      const bubble = document.createElement('div');
      bubble.className = 'flex gap-3 ' + (isUser ? 'flex-row-reverse' : '');
      const avatar = document.createElement('div');
      avatar.className = 'w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 ' +
        (isUser ? 'bg-stone-200 text-stone-600' : 'bg-teal-100 text-teal-600 font-semibold');
      avatar.textContent = isUser ? 'You' : 'AI';
      const content = document.createElement('div');
      content.className = 'rounded-2xl max-w-[85%] px-4 py-3 shadow-sm ' +
        (isUser ? 'rounded-tr-none bg-teal-700 text-white' : 'rounded-tl-none bg-white border border-stone-200');
      const inner = document.createElement('div');
      inner.className = 'prose prose-sm ' + (isUser ? 'text-inherit' : 'text-stone-700');
      inner.innerHTML = text.replace(/\\n/g, '<br>').replace(/\\*\\*(.+?)\\*\\*/g, '<strong>$1</strong>');
      content.appendChild(inner);
      if (recommendations && recommendations.length > 0) {
        const recBlock = document.createElement('div');
        recBlock.className = 'mt-4 pt-4 border-t border-stone-200 space-y-4';
        recommendations.forEach(r => {
          const card = document.createElement('div');
          card.className = 'bg-stone-50 rounded-xl p-4';
          card.innerHTML = '<p class="font-semibold text-teal-800">' + escapeHtml(r.name) + '</p>' +
            '<p class="text-sm text-stone-600 mt-1">' + escapeHtml(r.reasoning) + '</p>' +
            (r.estimated_budget_min != null || r.estimated_budget_max != null
              ? '<p class="text-xs text-stone-500 mt-2">Budget: $' + (r.estimated_budget_min ?? '?') + ' – $' + (r.estimated_budget_max ?? '?') + '</p>'
              : '') +
            (r.best_travel_window ? '<p class="text-xs text-stone-500">Best time: ' + escapeHtml(r.best_travel_window) + '</p>' : '');
          recBlock.appendChild(card);
        });
        content.appendChild(recBlock);
      }
      bubble.appendChild(avatar);
      bubble.appendChild(content);
      chat.appendChild(bubble);
      chat.scrollTop = chat.scrollHeight;
    }

    function escapeHtml(s) {
      const div = document.createElement('div');
      div.textContent = s;
      return div.innerHTML;
    }

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const text = input.value.trim();
      if (!text) return;
      input.value = '';
      submit.disabled = true;
      appendMessage('user', text);
      try {
        const res = await fetch('/api/chat', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ message: text, session_id: sessionId })
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || 'Request failed');
        appendMessage('assistant', data.response, data.recommendations || null);
      } catch (err) {
        appendMessage('assistant', 'Error: ' + (err.message || 'Something went wrong. Check your API keys and try again.'));
      }
      submit.disabled = false;
    });
  </script>
</body>
</html>
"""


def get_html() -> str:
    """Return the full HTML for the travel planner UI."""
    return HTML_TEMPLATE
