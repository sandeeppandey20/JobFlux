let currentPage = 1;
const limit = 15;
let totalPages = 1;
let searchDebounce = null;

document.addEventListener('DOMContentLoaded', () => {
    loadStats();
    loadSourceHealth();
    loadJobs(1);

    // Event Listeners
    document.getElementById('btn-ingest').addEventListener('click', triggerIngestion);
    document.getElementById('input-search').addEventListener('input', () => {
        clearTimeout(searchDebounce);
        searchDebounce = setTimeout(() => { currentPage = 1; loadJobs(1); }, 300);
    });
    document.getElementById('input-location').addEventListener('input', () => {
        clearTimeout(searchDebounce);
        searchDebounce = setTimeout(() => { currentPage = 1; loadJobs(1); }, 300);
    });
    document.getElementById('filter-source').addEventListener('change', () => {
        currentPage = 1;
        loadJobs(1);
    });

    document.getElementById('btn-prev-page').addEventListener('click', () => {
        if (currentPage > 1) { loadJobs(currentPage - 1); }
    });
    document.getElementById('btn-next-page').addEventListener('click', () => {
        if (currentPage < totalPages) { loadJobs(currentPage + 1); }
    });

    document.getElementById('modal-close').addEventListener('click', closeModal);
    window.addEventListener('click', (e) => {
        if (e.target === document.getElementById('job-modal')) closeModal();
    });
});

async function loadStats() {
    try {
        const res = await fetch('/api/stats');
        if (!res.ok) return;
        const data = await res.json();

        document.getElementById('stat-total-jobs').textContent = data.total_jobs.toLocaleString();
        document.getElementById('stat-new-today').textContent = data.new_today.toLocaleString();
        
        if (data.last_sync) {
            const date = new Date(data.last_sync);
            document.getElementById('stat-last-sync').textContent = date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
        } else {
            document.getElementById('stat-last-sync').textContent = 'Never';
        }

        const healthEl = document.getElementById('stat-health-status');
        healthEl.textContent = data.health_status;
        healthEl.className = 'stat-value';
        if (data.health_status === 'HEALTHY') healthEl.style.color = '#10b981';
        else if (data.health_status === 'DEGRADED') healthEl.style.color = '#f59e0b';
        else healthEl.style.color = '#ef4444';
    } catch (err) {
        console.error('Failed to load stats:', err);
    }
}

async function loadSourceHealth() {
    try {
        const res = await fetch('/api/source-health');
        if (!res.ok) return;
        const data = await res.json();

        const container = document.getElementById('source-health-list');
        if (!data || data.length === 0) {
            container.innerHTML = '<div class="loading-spinner">No sources configured yet.</div>';
            return;
        }

        container.innerHTML = data.map(source => `
            <div class="health-card">
                <div class="health-header">
                    <span class="health-source-name">${escapeHtml(source.source)}</span>
                    <span class="health-badge badge-${source.status.toLowerCase()}">${source.status}</span>
                </div>
                <div class="health-details">
                    <div>Last Success: ${source.last_success ? formatDate(source.last_success) : 'Never'}</div>
                    <div>Jobs Last Run: <strong>${source.jobs_in_last_run}</strong></div>
                    ${source.consecutive_failures > 0 ? `<div>Consecutive Failures: <strong style="color:#ef4444">${source.consecutive_failures}</strong></div>` : ''}
                </div>
                ${source.last_error ? `<div class="health-error" title="${escapeHtml(source.last_error)}">${escapeHtml(source.last_error)}</div>` : ''}
            </div>
        `).join('');
    } catch (err) {
        console.error('Failed to load source health:', err);
    }
}

async function loadJobs(page = 1) {
    currentPage = page;
    const search = document.getElementById('input-search').value.trim();
    const location = document.getElementById('input-location').value.trim();
    const source = document.getElementById('filter-source').value.trim();

    const jobsContainer = document.getElementById('jobs-list');
    jobsContainer.innerHTML = '<div class="loading-spinner">Fetching listings...</div>';

    let url = `/api/jobs?page=${page}&limit=${limit}`;
    if (search) url += `&search=${encodeURIComponent(search)}`;
    if (location) url += `&location=${encodeURIComponent(location)}`;
    if (source) url += `&source=${encodeURIComponent(source)}`;

    try {
        const res = await fetch(url);
        if (!res.ok) throw new Error('Failed to fetch jobs');
        const data = await res.json();

        totalPages = data.total_pages;
        document.getElementById('jobs-count').textContent = data.total;
        document.getElementById('page-indicator').textContent = `Page ${data.page} of ${data.total_pages}`;
        
        document.getElementById('btn-prev-page').disabled = (data.page <= 1);
        document.getElementById('btn-next-page').disabled = (data.page >= data.total_pages);

        if (data.jobs.length === 0) {
            jobsContainer.innerHTML = '<div class="loading-spinner">No job listings found matching your criteria.</div>';
            return;
        }

        jobsContainer.innerHTML = data.jobs.map(job => `
            <div class="job-card" onclick="openJobModal(${job.id})">
                <div class="job-card-header">
                    <div>
                        <div class="job-title">${escapeHtml(job.title)}</div>
                        <div class="job-company">${escapeHtml(job.company)}</div>
                    </div>
                    <span class="badge-source">${escapeHtml(job.source)}</span>
                </div>
                <div class="job-meta">
                    <div class="meta-item">
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 2a8 8 0 0 0-8 8c0 5.25 8 12 8 12s8-6.75 8-12a8 8 0 0 0-8-8z"></path><circle cx="12" cy="10" r="3"></circle></svg>
                        <span>${escapeHtml(job.location)}</span>
                    </div>
                    ${job.published_at ? `
                        <div class="meta-item">
                            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"></circle><polyline points="12 6 12 12 16 14"></polyline></svg>
                            <span>Published ${formatDate(job.published_at)}</span>
                        </div>
                    ` : ''}
                    ${formatSalary(job) ? `<span class="salary-pill">${formatSalary(job)}</span>` : ''}
                </div>
            </div>
        `).join('');

    } catch (err) {
        jobsContainer.innerHTML = `<div class="loading-spinner" style="color:#ef4444">Error loading jobs: ${err.message}</div>`;
    }
}

async function triggerIngestion() {
    const btn = document.getElementById('btn-ingest');
    const sourceType = document.getElementById('source-select').value;

    btn.disabled = true;
    btn.querySelector('span').textContent = 'Ingesting...';

    try {
        const res = await fetch(`/api/ingest?source_type=${encodeURIComponent(sourceType)}`, { method: 'POST' });
        const result = await res.json();

        if (res.ok && (result.status === 'SUCCESS' || result.status === 'DEGRADED')) {
            showToast(
                `Ingestion Finished (${result.status}): Found ${result.jobs_found}, Inserted ${result.jobs_inserted}, Updated ${result.jobs_updated}`,
                result.status === 'SUCCESS' ? 'success' : 'warning'
            );
        } else {
            showToast(
                `Ingestion Failed (${result.status}): ${result.error_message || 'Unknown error'}`,
                'error'
            );
        }

        // Refresh stats, source health, and jobs feed
        await Promise.all([loadStats(), loadSourceHealth(), loadJobs(1)]);

    } catch (err) {
        showToast(`Request Error: ${err.message}`, 'error');
    } finally {
        btn.disabled = false;
        btn.querySelector('span').textContent = 'Trigger Ingestion';
    }
}

async function openJobModal(jobId) {
    const modal = document.getElementById('job-modal');
    const modalBody = document.getElementById('modal-body');
    modalBody.innerHTML = '<div class="loading-spinner">Loading job details...</div>';
    modal.classList.add('active');

    try {
        const res = await fetch(`/api/jobs/${jobId}`);
        if (!res.ok) throw new Error('Job not found');
        const job = await res.json();

        modalBody.innerHTML = `
            <div style="margin-bottom: 20px;">
                <span class="badge-source">${escapeHtml(job.source)}</span>
                <h2 style="font-size: 1.4rem; font-weight: 700; margin-top: 8px;">${escapeHtml(job.title)}</h2>
                <h4 style="color: var(--accent-primary); font-size: 1rem; margin-top: 4px;">${escapeHtml(job.company)}</h4>
                <p style="color: var(--text-secondary); font-size: 0.85rem; margin-top: 6px;">📍 ${escapeHtml(job.location)}</p>
            </div>
            ${formatSalary(job) ? `<div style="margin-bottom: 16px;"><span class="salary-pill">${formatSalary(job)}</span></div>` : ''}
            <div style="margin-bottom: 24px; max-height: 400px; overflow-y: auto; background: var(--bg-main); padding: 16px; border-radius: 8px; border: 1px solid var(--border-color); font-size: 0.9rem; line-height: 1.6;">
                ${job.description ? job.description : '<em>No detailed description provided.</em>'}
            </div>
            <div style="display: flex; gap: 12px; justify-content: flex-end;">
                <a href="${escapeHtml(job.job_url)}" target="_blank" rel="noopener noreferrer" class="btn btn-primary">
                    Apply on Original Site ↗
                </a>
            </div>
        `;
    } catch (err) {
        modalBody.innerHTML = `<div style="color:#ef4444">${err.message}</div>`;
    }
}

function closeModal() {
    document.getElementById('job-modal').classList.remove('active');
}

function showToast(message, type = 'success') {
    const container = document.getElementById('toast-container');
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.innerHTML = `<span>${escapeHtml(message)}</span>`;
    container.appendChild(toast);
    setTimeout(() => {
        toast.remove();
    }, 5000);
}

function formatSalary(job) {
    if (!job.salary_min && !job.salary_max) return null;
    const curr = job.salary_currency || 'USD';
    const period = job.salary_period ? `/${job.salary_period}` : '';
    if (job.salary_min && job.salary_max) {
        return `${curr} ${job.salary_min.toLocaleString()} - ${job.salary_max.toLocaleString()}${period}`;
    }
    return `${curr} ${(job.salary_min || job.salary_max).toLocaleString()}${period}`;
}

function formatDate(dateStr) {
    if (!dateStr) return '';
    const d = new Date(dateStr);
    return d.toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' });
}

function escapeHtml(str) {
    if (!str) return '';
    return String(str)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#039;');
}
