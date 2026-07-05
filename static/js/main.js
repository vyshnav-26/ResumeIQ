/* ── ResumeIQ — main.js v2 ────────────────────────────────────────────────── */

// Global Chart Instances to prevent overlap/hover bugs
let radarChartInstance = null;
let gaugeChartInstances = {};
let loadingInterval = null;

// DOM Elements
const viewLanding = document.getElementById('view-landing');
const viewUpload = document.getElementById('view-upload');
const viewLoading = document.getElementById('view-loading');
const viewDashboard = document.getElementById('view-dashboard');

const form = document.getElementById('analyseForm');
const errorBox = document.getElementById('errorBox');
const dropZone = document.getElementById('dropZone');
const fileInput = document.getElementById('resumeFile');
const browseBtn = document.getElementById('browseBtn');
const fileLabel = document.getElementById('fileLabel');

// Navigation Hooks
document.getElementById('btnGoToUpload').addEventListener('click', () => {
    switchView(viewLanding, viewUpload);
});
document.getElementById('btnBackToLanding').addEventListener('click', () => {
    switchView(viewUpload, viewLanding);
});
document.getElementById('btnBackToUpload').addEventListener('click', () => {
    switchView(viewDashboard, viewUpload);
    // Reset form
    form.reset();
    fileLabel.textContent = 'PDF up to 15 MB';
    fileLabel.style.color = 'var(--muted)';
});
document.getElementById('headerLogo').addEventListener('click', () => {
    // Navigate home
    if (!viewLanding.classList.contains('hidden')) return;
    const currentActive = [viewUpload, viewLoading, viewDashboard].find(v => !v.classList.contains('hidden'));
    if (currentActive) {
        switchView(currentActive, viewLanding);
        form.reset();
        fileLabel.textContent = 'PDF up to 15 MB';
        fileLabel.style.color = 'var(--muted)';
    }
});

// Drag & Drop event mapping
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
if (browseBtn) {
    browseBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        fileInput.click();
    });
}
fileInput.addEventListener('change', () => {
    if (fileInput.files[0]) {
        fileLabel.textContent = `✓ ${fileInput.files[0].name}`;
        fileLabel.style.color = 'var(--green)';
    }
});

// View switching logic (using View Transitions API if supported)
function switchView(fromView, toView) {
    const updateViews = () => {
        fromView.classList.add('hidden');
        toView.classList.remove('hidden');
        window.scrollTo({ top: 0, behavior: 'smooth' });
    };

    if (document.startViewTransition) {
        document.startViewTransition(updateViews);
    } else {
        // Fallback
        updateViews();
    }
}

// Progressive Loading Simulation helper
function startProgressiveLoading() {
    const steps = [
        { id: 'step-parse', duration: 1200 },
        { id: 'step-ats', duration: 1800 },
        { id: 'step-skills', duration: 2500 },
        { id: 'step-quality', duration: 2000 },
        { id: 'step-brief', duration: 2000 }
    ];

    // Reset step styles in UI
    steps.forEach(step => {
        const el = document.getElementById(step.id);
        if (el) {
            el.className = 'step-item';
            el.querySelector('.step-status-icon').textContent = '○';
        }
    });

    let currentIdx = 0;

    const runNextStep = () => {
        if (currentIdx >= steps.length) return;
        const current = steps[currentIdx];
        const el = document.getElementById(current.id);
        if (el) {
            el.classList.add('active');
            el.querySelector('.step-status-icon').textContent = '●';
        }

        loadingInterval = setTimeout(() => {
            if (el) {
                el.classList.remove('active');
                el.classList.add('done');
                el.querySelector('.step-status-icon').textContent = '✓';
            }
            currentIdx++;
            runNextStep();
        }, current.duration);
    };

    runNextStep();
}

function stopProgressiveLoading() {
    if (loadingInterval) {
        clearTimeout(loadingInterval);
        loadingInterval = null;
    }
}

// Form Submit Analysis flow
form.addEventListener('submit', async e => {
    e.preventDefault();
    clearError();
    
    // Switch to loading state
    switchView(viewUpload, viewLoading);
    startProgressiveLoading();

    const fd = new FormData(form);
    // If a PDF file was uploaded, remove the raw text field to clear confusion
    if (fileInput.files[0]) fd.delete('resume_text');

    try {
        const res = await fetch('/analyse', { 
            method: 'POST', 
            body: fd 
        });
        const data = await res.json();
        
        if (!res.ok) { 
            stopProgressiveLoading();
            switchView(viewLoading, viewUpload);
            showError(data.error || 'Resume analysis failed. Please verify the file.'); 
            return; 
        }
        
        // Success: instantly complete loading indicators and transition to dashboard
        stopProgressiveLoading();
        switchView(viewLoading, viewDashboard);
        renderDashboard(data);
        
    } catch (err) {
        stopProgressiveLoading();
        switchView(viewLoading, viewUpload);
        showError('Network error — check that the Flask server is running.');
    }
});

// Error handling helpers
function showError(msg) {
    errorBox.textContent = msg;
    errorBox.classList.remove('hidden');
    errorBox.scrollIntoView({ behavior: 'smooth', block: 'center' });
}
function clearError() {
    errorBox.classList.add('hidden');
    errorBox.textContent = '';
}

// Stats & Number counter animation
function animateNum(el, target, suffix = '', decimals = 0) {
    const duration = 1000;
    const start = performance.now();
    const from = 0;
    
    function step(now) {
        const t = Math.min((now - start) / duration, 1);
        const ease = t < .5 ? 2 * t * t : -1 + (4 - 2 * t) * t; // quadratic easing
        const val = from + (target - from) * ease;
        el.textContent = decimals ? val.toFixed(decimals) : Math.round(val);
        if (suffix) el.textContent += suffix;
        if (t < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
}

// Main Dashboard Renderer
function renderDashboard(data) {
    // 1. Meta / Profile Row
    document.getElementById('lblSeniority').textContent = data.seniority || 'N/A';
    
    const fallbackBadge = document.getElementById('lblFallback');
    if (data.is_fallback) {
        fallbackBadge.textContent = 'Fallback Mode (Local)';
        fallbackBadge.className = 'badge badge-outline';
        fallbackBadge.style.color = 'var(--amber)';
        fallbackBadge.style.borderColor = 'rgba(251, 191, 36, 0.4)';
    } else {
        fallbackBadge.textContent = 'AI Verified (Ollama)';
        fallbackBadge.className = 'badge';
        fallbackBadge.style.color = 'var(--accent)';
        fallbackBadge.style.borderColor = 'var(--border-hi)';
    }

    // 2. Animate Overall Hiring Readiness Score
    const overallScore = data.overall_hiring_readiness;
    const scoreValEl = document.getElementById('lblOverallScore');
    animateNum(scoreValEl, overallScore);
    
    // Animate SVG Ring
    const ring = document.getElementById('overallRing');
    const radius = 42;
    const circumference = 2 * Math.PI * radius; // ~263.89
    const offset = circumference - (overallScore / 100) * circumference;
    setTimeout(() => {
        ring.style.strokeDashoffset = offset;
    }, 150);

    // Style colors for overall ring based on range
    if (overallScore >= 75) {
        ring.style.stroke = 'var(--green)';
        scoreValEl.style.color = 'var(--green)';
    } else if (overallScore >= 50) {
        ring.style.stroke = 'var(--amber)';
        scoreValEl.style.color = 'var(--amber)';
    } else {
        ring.style.stroke = 'var(--red)';
        scoreValEl.style.color = 'var(--red)';
    }

    // 3. Render Recruiter's Narrative Brief
    document.getElementById('txtNarrative').textContent = data.fit_narrative;

    // 4. Render Skill Clouds (expandable rows with reasons)
    renderDetailedSkills('matchedSkillsList', data.matched_skills, 'matched');
    renderDetailedSkills('missingSkillsList', data.missing_skills, 'missing');

    // 5. Render programmatic ATS compatibility flaws
    renderAtsIssues('atsIssuesList', data.ats_issues);

    // 6. Render Quality Checks & Bullet suggestions
    renderQualityChecks(data.writing_checks);

    // 7. Render Charts
    renderCharts(data);
}

// Helper to draw detailed lists of skills with hover/expand reasons
function renderDetailedSkills(containerId, list, type) {
    const el = document.getElementById(containerId);
    el.innerHTML = '';
    
    if (!list || list.length === 0) {
        el.innerHTML = `<span style="color:var(--muted);font-size:13px">No items identified.</span>`;
        return;
    }

    list.forEach(item => {
        el.insertAdjacentHTML('beforeend', `
            <div class="reason-item">
                <span class="reason-skill ${type}">${item.name}</span>
                <p class="reason-text">${item.reason}</p>
            </div>
        `);
    });
}

// Helper to draw ATS compatibility report
function renderAtsIssues(containerId, issues) {
    const el = document.getElementById(containerId);
    el.innerHTML = '';

    if (!issues || issues.length === 0) {
        el.innerHTML = `
            <div class="ats-issue-item" style="border-left: 3px solid var(--green); background: rgba(52, 211, 153, 0.02)">
                <div class="ats-issue-header">
                    <span class="ats-issue-title" style="color: var(--green)">✓ No issues detected</span>
                    <span class="badge" style="background: rgba(52, 211, 153, 0.15); color: var(--green); border-color: rgba(52, 211, 153, 0.25)">Passed</span>
                </div>
                <p class="ats-issue-desc">Your document matches standard ATS structural specifications. Fonts, images, links, and layout elements are parseable.</p>
            </div>
        `;
        return;
    }

    issues.forEach(issue => {
        el.insertAdjacentHTML('beforeend', `
            <div class="ats-issue-item">
                <div class="ats-issue-header">
                    <span class="ats-issue-title">${issue.issue_type}</span>
                    <span class="ats-issue-badge">Deduction</span>
                </div>
                <p class="ats-issue-desc"><strong>Detected:</strong> ${issue.detected}</p>
                <p class="ats-issue-problem"><strong>ATS Risk:</strong> ${issue.why_problem}</p>
                <p class="ats-issue-fix"><strong>Action Fix:</strong> ${issue.how_to_fix}</p>
            </div>
        `);
    });
}

// Helper to draw Content writing checks and optimized bullet comparisons
function renderQualityChecks(checks) {
    // A. Quality Indicators
    updateQCItem('qcSummary', checks.summary);
    updateQCItem('qcEducation', checks.education);
    updateQCItem('qcWhitespace', checks.density);
    updateQCItem('qcVerbs', checks.action_verbs);

    // B. Optimized bullet points suggestions list
    const el = document.getElementById('bulletRewritesList');
    el.innerHTML = '';

    const suggestions = checks.bullets.suggestions || [];
    if (suggestions.length === 0) {
        el.innerHTML = `<span style="color:var(--muted);font-size:13px">All bullet points are strong! Lead action verbs and metrics were used correctly.</span>`;
        return;
    }

    suggestions.forEach(item => {
        el.insertAdjacentHTML('beforeend', `
            <div class="rewrite-item">
                <div class="rewrite-diff">
                    <div class="rd-row">
                        <span class="rd-label old">Original</span>
                        <p class="rd-text original">"${item.original_text}"</p>
                    </div>
                    <div class="rd-row">
                        <span class="rd-label new">Suggested</span>
                        <p class="rd-text suggested">"${item.suggested_text}"</p>
                    </div>
                </div>
                <div class="rewrite-rationale">
                    <strong>Why:</strong> ${item.rationale}
                </div>
            </div>
        `);
    });
}

function updateQCItem(elementId, check) {
    const el = document.getElementById(elementId);
    if (!el) return;

    const badge = el.querySelector('.qc-badge');
    const feedback = el.querySelector('.qc-feedback');

    feedback.textContent = check.feedback;
    badge.textContent = `${check.score}%`;
    badge.className = 'qc-badge'; // reset

    if (check.status === 'PASS' || check.score >= 70) {
        badge.classList.add('pass');
    } else {
        badge.classList.add('fail');
    }
}

// Helper to render all Chart.js visualizations
function renderCharts(data) {
    // Cleanup previous chart instances to avoid canvas render leak
    if (radarChartInstance) radarChartInstance.destroy();
    for (const key in gaugeChartInstances) {
        if (gaugeChartInstances[key]) gaugeChartInstances[key].destroy();
    }

    // A. RADAR CHART
    const categories = Object.keys(data.skills_by_category);
    const radarData = categories.map(cat => {
        // Calculate dynamic depth. Since LLM lists items, we can scale this
        // to show depth based on the number of skills listed. Maximum count capped at 8 for standard radar scaling.
        const count = data.skills_by_category[cat].length;
        return Math.min((count / 8) * 100, 100);
    });

    const ctxRadar = document.getElementById('radarChart').getContext('2d');
    radarChartInstance = new Chart(ctxRadar, {
        type: 'radar',
        data: {
            labels: categories,
            datasets: [{
                label: 'Category Depth',
                data: radarData,
                backgroundColor: 'rgba(99, 179, 244, 0.15)',
                borderColor: '#63b3f4',
                borderWidth: 2,
                pointBackgroundColor: '#a78bfa',
                pointBorderColor: '#fff',
                pointHoverBackgroundColor: '#fff',
                pointHoverBorderColor: '#a78bfa'
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                r: {
                    angleLines: { color: 'rgba(255, 255, 255, 0.05)' },
                    grid: { color: 'rgba(255, 255, 255, 0.05)' },
                    pointLabels: {
                        color: '#7a8aa8',
                        font: { family: 'DM Sans', size: 10 }
                    },
                    ticks: { display: false, stepSize: 20 },
                    suggestedMin: 0,
                    suggestedMax: 100
                }
            },
            plugins: {
                legend: { display: false }
            }
        }
    });

    // B. SIX CORE GAUGE CHARTS
    const gauges = [
        { id: 'gaugeSkills', valId: 'valSkills', score: data.match_percentage, color: '#34d399' },
        { id: 'gaugeAts', valId: 'valAts', score: data.ats_score, color: '#63b3f4' },
        { id: 'gaugeQuality', valId: 'valQuality', score: data.quality_score, color: '#fbbf24' },
        { id: 'gaugeExperience', valId: 'valExperience', score: data.experience_score, color: '#a78bfa' },
        { id: 'gaugeEducation', valId: 'valEducation', score: data.education_score, color: '#60a5fa' },
        { id: 'gaugeProjects', valId: 'valProjects', score: data.project_score, color: '#f87171' }
    ];

    gauges.forEach(gauge => {
        const score = gauge.score;
        
        // Animate label percentage text
        const valEl = document.getElementById(gauge.valId);
        animateNum(valEl, score, '%');

        // Draw ring chart
        const ctxGauge = document.getElementById(gauge.id).getContext('2d');
        gaugeChartInstances[gauge.id] = new Chart(ctxGauge, {
            type: 'doughnut',
            data: {
                datasets: [{
                    data: [score, 100 - score],
                    backgroundColor: [gauge.color, 'rgba(255, 255, 255, 0.05)'],
                    borderWidth: 0
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: '80%',
                plugins: {
                    tooltip: { enabled: false },
                    legend: { display: false }
                }
            }
        });
    });
}