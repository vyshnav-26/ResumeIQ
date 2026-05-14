/* ── ResumeIQ — main.js ────────────────────────────────────────────────── */

const form = document.getElementById('analyseForm');
const spinner = document.getElementById('spinner');
const analyseBtn = document.getElementById('analyseBtn');
const errorBox = document.getElementById('errorBox');
const results = document.getElementById('results');
const dropZone = document.getElementById('dropZone');
const fileInput = document.getElementById('resumeFile');
const fileLabel = document.getElementById('fileLabel');

// ── Drag & drop ────────────────────────────────────────────────────────────
['dragenter', 'dragover'].forEach(evt =>
    dropZone.addEventListener(evt, e => { e.preventDefault(); dropZone.classList.add('dragover'); })
);
['dragleave', 'drop'].forEach(evt =>
    dropZone.addEventListener(evt, e => { e.preventDefault(); dropZone.classList.remove('dragover'); })
);
dropZone.addEventListener('drop', e => {
    const file = e.dataTransfer.files[0];
    if (file && file.type === 'application/pdf') {
        const dt = new DataTransfer();
        dt.items.add(file);
        fileInput.files = dt.files;
        fileLabel.textContent = `✓ ${file.name}`;
        fileLabel.style.color = 'var(--green)';
    }
});
dropZone.addEventListener('click', () => fileInput.click());
fileInput.addEventListener('change', () => {
    if (fileInput.files[0]) {
        fileLabel.textContent = `✓ ${fileInput.files[0].name}`;
        fileLabel.style.color = 'var(--green)';
    }
});

// ── Form submit ────────────────────────────────────────────────────────────
form.addEventListener('submit', async e => {
    e.preventDefault();
    clearError();
    setLoading(true);

    const fd = new FormData(form);
    // If file selected, remove text field (file takes precedence)
    if (fileInput.files[0]) fd.delete('resume_text');

    try {
        const res = await fetch('/analyse', { method: 'POST', body: fd });
        const data = await res.json();
        if (!res.ok) { showError(data.error || 'Analysis failed.'); return; }
        renderResults(data);
    } catch (err) {
        showError('Network error — is the Flask server running?');
    } finally {
        setLoading(false);
    }
});

// ── State helpers ──────────────────────────────────────────────────────────
function setLoading(on) {
    analyseBtn.classList.toggle('hidden', on);
    spinner.classList.toggle('hidden', !on);
}
function showError(msg) {
    errorBox.textContent = msg;
    errorBox.classList.remove('hidden');
}
function clearError() {
    errorBox.classList.add('hidden');
    errorBox.textContent = '';
}

// ── Animate counter ────────────────────────────────────────────────────────
function animateNum(el, target, suffix = '', decimals = 0) {
    const duration = 900;
    const start = performance.now();
    const from = 0;
    function step(now) {
        const t = Math.min((now - start) / duration, 1);
        const ease = t < .5 ? 2 * t * t : -1 + (4 - 2 * t) * t;
        const val = from + (target - from) * ease;
        el.textContent = decimals ? val.toFixed(decimals) : Math.round(val);
        if (suffix) el.textContent += suffix;
        if (t < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
}

// ── Render results ─────────────────────────────────────────────────────────
function renderResults(d) {
    results.classList.remove('hidden');
    results.scrollIntoView({ behavior: 'smooth', block: 'start' });

    // Score
    const scoreEl = document.getElementById('scoreNum');
    animateNum(scoreEl, d.match_percentage, '', 1);

    // Stats
    animateNum(document.getElementById('statResume'), d.total_resume_skills);
    animateNum(document.getElementById('statJD'), d.total_jd_skills);
    animateNum(document.getElementById('statMatched'), d.matched_skills.length);
    animateNum(document.getElementById('statMissing'), d.missing_skills.length);

    // Colour score chip
    const chip = document.getElementById('scoreChip');
    const pct = d.match_percentage;
    chip.style.borderColor = pct >= 70 ? 'rgba(52,211,153,.4)' : pct >= 40 ? 'rgba(251,191,36,.4)' : 'rgba(248,113,113,.4)';
    scoreEl.style.color = pct >= 70 ? 'var(--green)' : pct >= 40 ? 'var(--amber)' : 'var(--red)';

    // Progress bar
    const fill = document.getElementById('progressFill');
    const pctText = document.getElementById('progressPct');
    setTimeout(() => { fill.style.width = pct + '%'; pctText.textContent = pct + '%'; }, 100);
    fill.style.background =
        pct >= 70 ? 'linear-gradient(90deg,#059669,#34d399)' :
            pct >= 40 ? 'linear-gradient(90deg,#d97706,#fbbf24)' :
                'linear-gradient(90deg,#b91c1c,#f87171)';

    // Skill clouds
    renderCloud('matchedCloud', d.matched_skills, 'matched');
    renderCloud('missingCloud', d.missing_skills, 'missing');

    // Strength areas
    renderStrengths(d.strength_areas);

    // Suggestions
    renderSuggestions(d.suggestions);

    // Category breakdown
    renderCategories(d.skill_categories);
}

function renderCloud(id, skills, type) {
    const el = document.getElementById(id);
    el.innerHTML = '';
    if (!skills.length) {
        el.innerHTML = `<span style="color:var(--muted);font-size:13px">None detected</span>`;
        return;
    }
    skills.forEach((s, i) => {
        const tag = document.createElement('span');
        tag.className = `skill-tag ${type}`;
        tag.textContent = s;
        tag.style.animationDelay = `${i * 35}ms`;
        el.appendChild(tag);
    });
}

function renderStrengths(areas) {
    const el = document.getElementById('strengthList');
    el.innerHTML = '';
    if (!areas.length) {
        el.innerHTML = `<span style="color:var(--muted);font-size:13px">No dominant areas found — broaden your skill set.</span>`;
        return;
    }
    areas.forEach(a => {
        const pct = Math.round((a.count / a.total) * 100);
        el.insertAdjacentHTML('beforeend', `
      <div class="strength-item">
        <div class="strength-header">
          <span class="strength-name">${a.category}</span>
          <span class="strength-count">${a.count}/${a.total}</span>
        </div>
        <div class="strength-track">
          <div class="strength-fill" style="width:0" data-w="${pct}%"></div>
        </div>
        <div class="strength-skills">${a.skills.slice(0, 5).join(' · ')}</div>
      </div>
    `);
    });
    // Animate bars
    setTimeout(() => {
        el.querySelectorAll('.strength-fill').forEach(b => b.style.width = b.dataset.w);
    }, 200);
}

function renderSuggestions(tips) {
    const el = document.getElementById('suggestionsList');
    el.innerHTML = '';
    tips.forEach((t, i) => {
        const li = document.createElement('li');
        li.textContent = t;
        li.style.animationDelay = `${i * 60}ms`;
        el.appendChild(li);
    });
}

function renderCategories(cats) {
    const el = document.getElementById('catGrid');
    el.innerHTML = '';
    const entries = Object.entries(cats);
    if (!entries.length) {
        el.innerHTML = `<span style="color:var(--muted);font-size:13px">No categorised skills found.</span>`;
        return;
    }
    entries.forEach(([cat, skills]) => {
        el.insertAdjacentHTML('beforeend', `
      <div class="cat-item">
        <div class="cat-name">${cat}</div>
        <div class="cat-skills">
          ${skills.map(s => `<span class="cat-skill-tag">${s}</span>`).join('')}
        </div>
      </div>
    `);
    });
}