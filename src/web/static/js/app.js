class NotificationController {
    constructor(messages) {
        this.messages = messages || {
            email: ["Invalid email"], phone: ["Invalid phone number"],
            birthday: ["Invalid birthday"], language: ["Invalid characters used"],
            success: ["Success"], error: ["Error occurred"]
        };
        this.counters = { email: 0, phone: 0, birthday: 0, language: 0, success: 0, error: 0 };
    }

    getMessage(type) {
        const pool = this.messages[type] || this.messages['error'];
        const msg = pool[this.counters[type] % pool.length];
        this.counters[type]++;
        return msg;
    }

    interpretBackendError(msg) {
        const lower = (msg || "").toLowerCase();
        if (lower.includes('email')) return 'email';
        if (lower.includes('phone')) return 'phone';
        if (lower.includes('birthday')) return 'birthday';
        if (lower.includes('latin') || lower.includes('language') || lower.includes('alphanumeric') || lower.includes('empty')) return 'language';
        return 'error';
    }
}

const uxMessagesElement = document.getElementById('uxMessagesData');
let uxMessages = null;
if (uxMessagesElement) {
    try {
        uxMessages = JSON.parse(uxMessagesElement.textContent);
    } catch (e) {
        console.error("Failed to parse UX messages", e);
    }
}
const notifier = new NotificationController(uxMessages);

document.addEventListener('DOMContentLoaded', () => {

    // DOM Elements
    const searchInput = document.getElementById('searchInput');
    const tableHeaders = document.querySelectorAll('.sortable');

    const contactModal = document.getElementById('contactModal'); // ✅ FIX: was missing
    const exportModal = document.getElementById('exportModal');
    const importModal = document.getElementById('importModal');
    const closeButtons = document.querySelectorAll('.close-modal, .close-import-modal');

    const addContactBtn = document.getElementById('addContactBtn');
    const importBtn = document.getElementById('importBtn');
    const exportBtn = document.getElementById('exportBtn');
    const contactForm = document.getElementById('contactForm');
    const executeExportBtn = document.getElementById('executeExportBtn');
    const executeImportBtn = document.getElementById('executeImportBtn');
    const cancelContactBtn = document.getElementById('cancelContactBtn');

    // Drag-and-drop Elements
    const dragDropZone = document.getElementById('dragDropZone');
    const importFileInput = document.getElementById('importFileInput');
    const importPreview = document.getElementById('importPreview');
    const previewFormat = document.getElementById('previewFormat');
    const previewCount = document.getElementById('previewCount');

    let currentSort = '';
    let currentDesc = false;
    let currentSearch = '';
    let pendingImportFile = null;

    // --- PHASE 6: Column Filters State ---
    let currentContactsData = [];
    const filterState = {
        emails: new Set(),
        birthday: new Set(),
        tags: new Set()
    };

    // Cache to avoid stuffing JSON into data-attributes (safer + faster)
    const contactCacheByName = new Map();

    // Small helpers
    function safeStr(v) { return (v ?? '').toString(); }

    function getEmailDomain(email) {
        const e = safeStr(email).trim().toLowerCase();
        const at = e.lastIndexOf('@');
        if (at < 0 || at === e.length - 1) return null;
        const domain = e.slice(at + 1).trim();
        if (!domain) return null;
        return '@' + domain;
    }

    function getBirthMonthFromISO(isoStr) {
        // Avoid Date() timezone drift by parsing manually (YYYY-MM-DD)
        const m = safeStr(isoStr).match(/^(\d{4})-(\d{2})-(\d{2})$/);
        if (!m) return null;
        const month = parseInt(m[2], 10);
        if (!month || month < 1 || month > 12) return null;
        return String(month);
    }

    checkWelcomeModal();
    loadContacts();

    // Setup input listeners for real-time validation
    const validators = {
        'Name': { required: true, regex: /^[A-Za-z\s\-]+$/, msgType: 'language' },
        'Phones': { required: false, split: true, regex: /^\+(380\d{9}|1\d{10}|44\d{10}|[34]\d{8,14})$/, msgType: 'phone' },
        'Emails': { required: false, split: true, regex: /^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-]{2,24}$/, msgType: 'email' },
        'Birthday': {
            required: false,
            custom: (val) => {
                // Accept DD.MM.YYYY, DD/MM/YYYY, or YYYY-MM-DD
                const fmts = [
                    { re: /^(\d{2})\.(\d{2})\.(\d{4})$/, d: 1, m: 2, y: 3 },
                    { re: /^(\d{2})\/(\d{2})\/(\d{4})$/, d: 1, m: 2, y: 3 },
                    { re: /^(\d{4})-(\d{2})-(\d{2})$/, y: 1, m: 2, d: 3 },
                ];
                for (const f of fmts) {
                    const mm = val.match(f.re);
                    if (mm) {
                        const yr = parseInt(mm[f.y], 10), mo = parseInt(mm[f.m], 10), dy = parseInt(mm[f.d], 10);
                        const dt = new Date(yr, mo - 1, dy);
                        if (isNaN(dt) || yr < 1900 || dt > new Date()) return false;
                        if (dt.getFullYear() !== yr || dt.getMonth() !== mo - 1 || dt.getDate() !== dy) return false;
                        return true;
                    }
                }
                return false;
            },
            msgType: 'birthday'
        },
        'Tags': { required: false, split: true, regex: /^[A-Za-z0-9\s\-]+$/, msgType: 'language' },
        'Notes': { required: false, split: true, regex: /^[A-Za-z0-9\s\-\.,!?\'\"()]+$/, msgType: 'language' }
    };

    function validateField(suffix, showUI = true) {
        const input = document.getElementById('contact' + suffix);
        const rules = validators[suffix];
        if (!input || !rules) return true;

        let val = input.value.trim();
        let isValid = true;

        if (rules.required && !val) {
            isValid = false;
        } else if (val) {
            if (rules.split) {
                const parts = val.split(',');
                for (let part of parts) {
                    part = part.trim();
                    if (part.length > 0 && rules.regex && !rules.regex.test(part)) {
                        isValid = false;
                    }
                }
            } else if (rules.regex) {
                if (!rules.regex.test(val)) isValid = false;
            } else if (rules.custom) {
                if (!rules.custom(val)) isValid = false;
            }
        }

        if (showUI) {
            const errDiv = document.getElementById('error-' + suffix.toLowerCase());
            if (!isValid) {
                if (!input.classList.contains('input-invalid') || (errDiv && errDiv.innerText === '')) {
                    setInlineError('contact' + suffix, 'error-' + suffix.toLowerCase(), notifier.getMessage(rules.msgType));
                }
            } else {
                input.classList.remove('input-invalid');
                if (errDiv) {
                    errDiv.style.display = 'none';
                    errDiv.innerText = '';
                }
            }
        }
        return isValid;
    }

    function checkFormValidity() {
        let isFormValid = true;
        Object.keys(validators).forEach(suffix => {
            if (!validateField(suffix, false)) isFormValid = false;
        });
        const saveBtn = document.getElementById('saveContactBtn');
        if (saveBtn) saveBtn.disabled = !isFormValid;
        return isFormValid;
    }

    Object.keys(validators).forEach(suffix => {
        const el = document.getElementById('contact' + suffix);
        if (el) {
            el.addEventListener('input', () => { validateField(suffix, true); checkFormValidity(); });
            el.addEventListener('blur', () => { validateField(suffix, true); checkFormValidity(); });
        }
    });

    // Events
    if (searchInput) {
        searchInput.addEventListener('input', (e) => {
            currentSearch = e.target.value;
            loadContacts();
        });
    }

    // Hotkeys (Phase 7 - Polish)
    window.addEventListener('keydown', (e) => {
        if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
            e.preventDefault();
            if (searchInput) searchInput.focus();
        }
    });

    tableHeaders.forEach(th => {
        th.addEventListener('click', (e) => {
            // Ignore if clicking on a filter icon
            if (e.target.closest('.filter-icon')) return;

            const requestedSort = th.dataset.sort;
            if (currentSort === requestedSort) {
                currentDesc = !currentDesc;
            } else {
                currentSort = requestedSort;
                currentDesc = false;
            }

            tableHeaders.forEach(header => {
                header.innerHTML = header.innerHTML.replace(' ⇡', ' ⇕').replace(' ⇣', ' ⇕');
            });
            th.innerHTML = th.innerHTML.replace(' ⇕', currentDesc ? ' ⇣' : ' ⇡').replace(' ⇡', currentDesc ? ' ⇣' : ' ⇡');

            loadContacts();
        });
    });

    if (addContactBtn) addContactBtn.addEventListener('click', () => openModal());

    closeButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            if (contactModal) contactModal.style.display = 'none';
            if (exportModal) exportModal.style.display = 'none';
            if (importModal) importModal.style.display = 'none';
            clearInlineErrors();
            resetImportState();
        });
    });

    if (cancelContactBtn) {
        cancelContactBtn.addEventListener('click', () => {
            if (contactModal) contactModal.style.display = 'none';
            clearInlineErrors();
        });
    }

    window.addEventListener('click', (e) => {
        // Only close Export/Import on outside click (Phase 3 constraint - don't lose data)
        if (exportModal && e.target === exportModal) exportModal.style.display = 'none';
        if (importModal && e.target === importModal) { importModal.style.display = 'none'; resetImportState(); }
    });

    window.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            if (contactModal) contactModal.style.display = 'none';
            if (exportModal) exportModal.style.display = 'none';
            if (importModal && importModal.style.display === 'block') { importModal.style.display = 'none'; resetImportState(); }
            clearInlineErrors();
        }
    });

    if (contactForm) {
        contactForm.addEventListener('submit', (e) => {
            e.preventDefault();
            saveContact();
        });
    }

    // UX EXPORT MODAL LOGIC (PHASE 3)
    if (exportBtn) {
        exportBtn.addEventListener('click', () => {
            if (exportModal) exportModal.style.display = 'block';
        });
    }

    if (executeExportBtn) {
        executeExportBtn.addEventListener('click', async () => {
            const formatEl = document.getElementById('exportFormat');
            const format = formatEl ? formatEl.value : 'json';
            const confirmed = await showConfirm('Confirm Export', 'This will download your current contacts as a ' + format.toUpperCase() + ' file. Proceed?');
            if (!confirmed) return;

            const username = localStorage.getItem('addressBookUsername') || 'data';
            window.location.href = `/api/export?format=${encodeURIComponent(format)}&user=${encodeURIComponent(username)}`;
            if (exportModal) exportModal.style.display = 'none';
        });
    }

    // UX IMPORT MODAL LOGIC (PHASE 4)
    if (importBtn) {
        importBtn.addEventListener('click', () => {
            resetImportState();
            if (importModal) importModal.style.display = 'block';
        });
    }

    if (dragDropZone && importFileInput) {
        dragDropZone.addEventListener('click', () => {
            importFileInput.click();
        });

        dragDropZone.addEventListener('dragover', (e) => {
            e.preventDefault();
            dragDropZone.style.borderColor = 'var(--primary)';
            dragDropZone.style.background = 'var(--primary-glow)';
        });

        dragDropZone.addEventListener('dragleave', (e) => {
            e.preventDefault();
            dragDropZone.style.borderColor = 'var(--border)';
            dragDropZone.style.background = 'transparent';
        });

        dragDropZone.addEventListener('drop', (e) => {
            e.preventDefault();
            dragDropZone.style.borderColor = 'var(--border)';
            dragDropZone.style.background = 'transparent';
            if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
                handleFileUpload(e.dataTransfer.files[0]);
            }
        });

        importFileInput.addEventListener('change', (e) => {
            if (e.target.files && e.target.files.length > 0) {
                handleFileUpload(e.target.files[0]);
            }
        });
    }

    function handleFileUpload(file) {
        pendingImportFile = file;
        const ext = file.name.split('.').pop().toLowerCase();

        // Fast UI spoof for format before full server ingest parsing (which happens at execute)
        if (previewFormat) previewFormat.innerText = ext.toUpperCase();
        if (previewCount) previewCount.innerText = "Ready to merge";
        if (importPreview) importPreview.style.display = 'block';
        if (executeImportBtn) executeImportBtn.disabled = false;
    }

    function resetImportState() {
        pendingImportFile = null;
        if (importFileInput) importFileInput.value = '';
        if (importPreview) importPreview.style.display = 'none';
        if (executeImportBtn) executeImportBtn.disabled = true;
        if (dragDropZone) {
            dragDropZone.style.borderColor = 'var(--border)';
            dragDropZone.style.background = 'transparent';
        }
    }

    if (executeImportBtn) {
        executeImportBtn.addEventListener('click', async () => {
            if (!pendingImportFile) return;

            const confirmed = await showConfirm('Confirm Import', 'Are you sure you wish to merge these contacts? Missing fields will be populated.');
            if (!confirmed) return;

            const origText = executeImportBtn.innerText;
            executeImportBtn.innerHTML = '<span class="loading-spinner"></span> Importing...';
            executeImportBtn.disabled = true;

            const formData = new FormData();
            formData.append('file', pendingImportFile);

            try {
                const res = await fetch('/api/import', { method: 'POST', body: formData });
                const contentType = res.headers.get('content-type') || '';
                const data = contentType.includes('application/json') ? await res.json() : { status: 'error', message: 'Invalid server response.' };

                if (importModal) importModal.style.display = 'none';
                resetImportState();

                if (res.ok && data.status === 'success') {
                    let msg = `Import complete — ${data.imported} added, ${data.merged} merged, ${data.skipped} skipped.`;
                    if (data.warnings && data.warnings.length > 0) {
                        msg += ` (${data.warnings.length} warning${data.warnings.length > 1 ? 's' : ''})`;
                    }
                    showToast(msg, 'success');
                    loadContacts();
                } else {
                    showToast(typeof data.message === 'string' ? data.message : "An unknown error occurred", 'error');
                }
            } catch (err) {
                if (importModal) importModal.style.display = 'none';
                showToast('Failed to upload or parse data appropriately.', 'error');
            } finally {
                executeImportBtn.innerHTML = origText;
                executeImportBtn.disabled = false;
            }
        });
    }

    // Phase 5: Toast Notifications
    function showToast(message, type = 'info') {
        let container = document.getElementById('toast-container');
        if (!container) {
            container = document.createElement('div');
            container.id = 'toast-container';
            document.body.appendChild(container);
        }

        const toast = document.createElement('div');
        toast.className = `toast ${type}`;

        let icon = 'ℹ️';
        if (type === 'success') icon = '✅';
        if (type === 'error') icon = '❌';

        toast.innerHTML = `<span>${icon}</span> <div>${escapeHtml(message)}</div>`;
        container.appendChild(toast);

        setTimeout(() => {
            toast.classList.add('fade-out');
            toast.addEventListener('animationend', () => toast.remove());
        }, 3500);
    }

    // Functions
    function showConfirm(title, message, isAlert = false) {
        return new Promise((resolve) => {
            const modal = document.getElementById('confirmModal');
            const titleEl = document.getElementById('confirmTitle');
            const msgEl = document.getElementById('confirmMessage');
            const yesBtn = document.getElementById('confirmYesBtn');
            const noBtn = document.getElementById('confirmNoBtn');

            if (!modal || !titleEl || !msgEl || !yesBtn || !noBtn) {
                // Hard fallback: never block user flow
                resolve(window.confirm(message));
                return;
            }

            titleEl.innerText = title;
            msgEl.innerText = message;

            yesBtn.innerText = isAlert ? 'OK' : 'Confirm';
            noBtn.style.display = isAlert ? 'none' : 'inline-block';

            modal.style.display = 'block';
            yesBtn.focus();

            const cleanup = () => {
                modal.style.display = 'none';
                yesBtn.removeEventListener('click', onYes);
                noBtn.removeEventListener('click', onNo);
            };

            const onYes = () => { cleanup(); resolve(true); };
            const onNo = () => { cleanup(); resolve(false); };

            yesBtn.addEventListener('click', onYes);
            noBtn.addEventListener('click', onNo);
        });
    }

    function setInlineError(fieldId, errorId, message) {
        const input = document.getElementById(fieldId);
        const errDiv = document.getElementById(errorId);
        if (!input || !errDiv) return;
        input.classList.add('input-invalid');
        errDiv.innerText = message;
        errDiv.style.display = 'block';
    }

    function clearInlineErrors() {
        document.querySelectorAll('.inline-error').forEach(el => {
            el.style.display = 'none';
            el.innerText = '';
        });
        document.querySelectorAll('.input-invalid').forEach(el => {
            el.classList.remove('input-invalid');
        });
        const generalErr = document.getElementById('error-general');
        if (generalErr) {
            generalErr.style.display = 'none';
            generalErr.innerText = '';
        }
    }

    async function loadContacts() {
        let url = '/api/contacts?';
        if (currentSearch) url += `q=${encodeURIComponent(currentSearch)}&`;
        if (currentSort) url += `sort=${encodeURIComponent(currentSort)}&desc=${encodeURIComponent(String(currentDesc))}&`;

        try {
            const res = await fetch(url);
            if (!res.ok) {
                showToast(`Failed to load contacts (HTTP ${res.status}).`, 'error');
                currentContactsData = [];
                applyClientSideFilters();
                updateFilterUI();
                return;
            }
            const contentType = res.headers.get('content-type') || '';
            if (!contentType.includes('application/json')) {
                showToast('Failed to load contacts (invalid response).', 'error');
                currentContactsData = [];
                applyClientSideFilters();
                updateFilterUI();
                return;
            }

            const data = await res.json();
            currentContactsData = Array.isArray(data) ? data : [];
            contactCacheByName.clear();
            currentContactsData.forEach(r => {
                if (r && typeof r.name === 'string') contactCacheByName.set(r.name, r);
            });

            applyClientSideFilters();
            updateFilterUI();
        } catch (e) {
            showToast('Network error while loading contacts.', 'error');
            currentContactsData = [];
            applyClientSideFilters();
            updateFilterUI();
        }
    }

    function applyClientSideFilters() {
        let filtered = currentContactsData;

        // Apply Emails Filter
        if (filterState.emails.size > 0) {
            filtered = filtered.filter(contact => {
                const emails = Array.isArray(contact.emails) ? contact.emails : [];
                return emails.some(email => {
                    const domain = getEmailDomain(email);
                    return domain ? filterState.emails.has(domain) : false;
                });
            });
        }

        // Apply Birthday Month Filter
        if (filterState.birthday.size > 0) {
            filtered = filtered.filter(contact => {
                if (!contact.birthday) return false;
                const monthStr = getBirthMonthFromISO(contact.birthday);
                return monthStr ? filterState.birthday.has(monthStr) : false;
            });
        }

        // Apply Tags Filter
        if (filterState.tags.size > 0) {
            filtered = filtered.filter(contact => {
                const tags = Array.isArray(contact.tags) ? contact.tags : [];
                return tags.some(tag => filterState.tags.has(tag));
            });
        }

        renderTable(filtered);
    }

    function renderTable(records) {
        const tbody = document.querySelector('#contactsTable tbody');
        if (!tbody) return;

        tbody.innerHTML = '';

        if (!records || records.length === 0) {
            tbody.innerHTML = '<tr><td colspan="8" style="text-align:center;padding:3rem;color:var(--text-muted);">No contacts found. Add one above!</td></tr>';
            return;
        }

        // Build rows
        records.forEach(r => {
            const tr = document.createElement('tr');

            // Birthday wrapper: days badge + age badge
            let bdayCell = '<span style="color:var(--text-muted)">—</span>';
            if (r.days_to_birthday !== null && r.days_to_birthday !== undefined) {
                const isToday = r.days_to_birthday === 0;
                const todayClass = isToday ? ' today' : '';
                const dayLabel = isToday ? '🎉 Today!' : `${r.days_to_birthday}d`;
                const ageLabel = r.age_next !== null && r.age_next !== undefined
                    ? `${r.age_next} yrs` + (isToday ? ' 🎉' : '')
                    : '';
                bdayCell = `
                    <div class="birthday-wrapper">
                        <span class="days-badge${todayClass}">${dayLabel}</span>
                        ${ageLabel ? `<span class="age-badge${todayClass}">${ageLabel}</span>` : ''}
                    </div>
                `;
            }

            // Notes cell (clamped, with expand)
            const notesArr = Array.isArray(r.notes) ? r.notes : [];
            const notesStr = escapeHtml(notesArr.join('; '));
            const notesCell = `
                <div class="notes-text">${notesStr || '<span style="color:var(--text-muted)">—</span>'}</div>
                ${notesStr.length > 80 ? '<span class="notes-more" onclick="this.previousElementSibling.style[\'webkitLineClamp\']=\'unset\';this.style.display=\'none\';">Read more</span>' : ''}
            `;

            const phones = Array.isArray(r.phones) ? r.phones : [];
            const emails = Array.isArray(r.emails) ? r.emails : [];
            const tags = Array.isArray(r.tags) ? r.tags : [];

            tr.innerHTML = `
                <td><strong>${escapeHtml(r.name)}</strong></td>
                <td>${escapeHtml(phones.join(', ')) || '<span style="color:var(--text-muted)">—</span>'}</td>
                <td>${escapeHtml(emails.join(', ')) || '<span style="color:var(--text-muted)">—</span>'}</td>
                <td>${r.birthday ? formatDateDisplay(r.birthday) : '<span style="color:var(--text-muted)">—</span>'}</td>
                <td>${bdayCell}</td>
                <td class="cell-tags">${tags.map(t => `<span class="tag">${escapeHtml(t)}</span>`).join('') || '<span style="color:var(--text-muted)">—</span>'}</td>
                <td class="cell-notes">${notesCell}</td>
                <td class="actions-cell">
                    <button class="btn btn-small btn-primary edit-btn" data-name="${escapeHtml(r.name)}">✏ Edit</button>
                    <button class="btn btn-small btn-danger delete-btn" data-name="${escapeHtml(r.name)}">🗑</button>
                </td>
            `;
            tbody.appendChild(tr);
        });

        // Wire actions without embedding JSON in HTML attributes
        document.querySelectorAll('.edit-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const name = e.target.dataset.name;
                const record = contactCacheByName.get(name);
                if (!record) {
                    showToast('Contact data not found. Please refresh.', 'error');
                    return;
                }
                openModal(record);
            });
        });

        document.querySelectorAll('.delete-btn').forEach(btn => {
            btn.addEventListener('click', async (e) => {
                const name = e.target.dataset.name;
                const confirmed = await showConfirm("Delete Contact", `Are you sure you want to permanently delete '${name}'?`);
                if (confirmed) {
                    deleteContact(name);
                }
            });
        });
    }

    function openModal(record = null) {
        clearInlineErrors();
        const modalTitle = document.getElementById('modalTitle');
        const originalNameEl = document.getElementById('originalName');
        const nameEl = document.getElementById('contactName');
        const phonesEl = document.getElementById('contactPhones');
        const emailsEl = document.getElementById('contactEmails');
        const birthdayEl = document.getElementById('contactBirthday');
        const tagsEl = document.getElementById('contactTags');
        const notesEl = document.getElementById('contactNotes');

        if (modalTitle) modalTitle.innerText = record ? 'Edit Contact' : 'Add Contact';
        if (originalNameEl) originalNameEl.value = record ? record.name : '';
        if (nameEl) nameEl.value = record ? record.name : '';
        if (phonesEl) phonesEl.value = record ? (record.phones || []).join(', ') : '';
        if (emailsEl) emailsEl.value = record ? (record.emails || []).join(', ') : '';
        if (birthdayEl) birthdayEl.value = record ? formatDateDisplay(record.birthday || '') : '';
        if (tagsEl) tagsEl.value = record ? (record.tags || []).join(', ') : '';
        if (notesEl) notesEl.value = record ? (record.notes || []).join(', ') : '';

        if (contactModal) contactModal.style.display = 'block';

        // Ensure form validation block handles empty "Add Contact" vs populated "Edit Contact"
        Object.keys(validators).forEach(suffix => validateField(suffix, false));
        checkFormValidity();
    }

    async function saveContact() {
        if (!checkFormValidity()) {
            Object.keys(validators).forEach(suffix => validateField(suffix, true));
            return;
        }
        clearInlineErrors();

        const originalName = safeStr(document.getElementById('originalName')?.value).trim();
        const name = safeStr(document.getElementById('contactName')?.value).trim();

        const phones = safeStr(document.getElementById('contactPhones')?.value)
            .split(',').map(s => s.trim()).filter(Boolean);

        const emails = safeStr(document.getElementById('contactEmails')?.value)
            .split(',').map(s => s.trim()).filter(Boolean);

        const birthdayRaw = safeStr(document.getElementById('contactBirthday')?.value).trim();
        // ✅ safer: normalize client-side to ISO for backend, but keep raw fallback
        const birthday = normalizeDateToISO(birthdayRaw);

        const tags = safeStr(document.getElementById('contactTags')?.value)
            .split(',').map(s => s.trim()).filter(Boolean);

        const notes = safeStr(document.getElementById('contactNotes')?.value)
            .split(',').map(s => s.trim()).filter(Boolean);

        const payload = { name, phones, emails, birthday, tags, notes };

        // Loading State on Save Button
        const saveBtn = document.getElementById('saveContactBtn');
        const origText = saveBtn ? saveBtn.innerText : 'Save';
        if (saveBtn) {
            saveBtn.innerHTML = '<span class="loading-spinner"></span> Saving...';
            saveBtn.disabled = true;
        }

        try {
            if (originalName) {
                // UPDATE
                const res = await fetch(`/api/contacts/${encodeURIComponent(originalName)}`, {
                    method: 'PUT',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload)
                });

                const contentType = res.headers.get('content-type') || '';
                const data = contentType.includes('application/json') ? await res.json() : { status: 'error', message: 'Invalid server response.' };

                if (res.ok && data.status === 'success') {
                    if (contactModal) contactModal.style.display = 'none';
                    showToast(notifier.getMessage('success'), 'success');
                    loadContacts();
                } else {
                    const errType = notifier.interpretBackendError(data.message);
                    setInlineError('contactName', 'error-general', notifier.getMessage(errType));
                    showToast("Failed to update contact.", 'error');
                }
                return;
            }

            // CREATE (safe 2-step: POST name -> PUT payload, rollback on PUT failure)
            const createRes = await fetch(`/api/contacts`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ name })
            });

            const createCT = createRes.headers.get('content-type') || '';
            const createData = createCT.includes('application/json') ? await createRes.json() : { status: 'error', message: 'Invalid server response.' };

            if (!createRes.ok || createData.status !== 'success') {
                const errType = notifier.interpretBackendError(createData.message);
                setInlineError('contactName', 'error-general', notifier.getMessage(errType));
                showToast("Failed to create contact.", 'error');
                return;
            }

            // Now apply full payload
            const putRes = await fetch(`/api/contacts/${encodeURIComponent(name)}`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });

            const putCT = putRes.headers.get('content-type') || '';
            const putData = putCT.includes('application/json') ? await putRes.json() : { status: 'error', message: 'Invalid server response.' };

            if (putRes.ok && putData.status === 'success') {
                if (contactModal) contactModal.style.display = 'none';
                showToast(notifier.getMessage('success'), 'success');
                loadContacts();
                return;
            }

            // ✅ rollback: remove the partially created record
            try {
                await fetch(`/api/contacts/${encodeURIComponent(name)}`, { method: 'DELETE' });
            } catch (_) {
                // ignore rollback network failures
            }

            const errType = notifier.interpretBackendError(putData.message);
            setInlineError('contactName', 'error-general', notifier.getMessage(errType));
            showToast("Failed to save contact details. No contact was created.", 'error');

        } catch (err) {
            setInlineError('contactName', 'error-general', notifier.getMessage('error'));
            showToast("Network Error.", 'error');
        } finally {
            if (saveBtn) {
                saveBtn.innerHTML = origText;
                saveBtn.disabled = false;
            }
        }
    }

    async function deleteContact(name) {
        try {
            const res = await fetch(`/api/contacts/${encodeURIComponent(name)}`, { method: 'DELETE' });
            const ct = res.headers.get('content-type') || '';
            const data = ct.includes('application/json') ? await res.json() : { status: 'error', message: 'Invalid server response.' };

            if (res.ok && data.status === 'success') {
                showToast("Contact deleted forever.", 'success');
                loadContacts();
            } else {
                showToast(notifier.getMessage(notifier.interpretBackendError(data.message)), 'error');
            }
        } catch (e) {
            showToast("Network Error.", 'error');
        }
    }

    function escapeHtml(unsafe) {
        return (unsafe || '').toString()
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#039;");
    }

    /** Convert YYYY-MM-DD (backend) to DD.MM.YYYY (UI display). */
    function formatDateDisplay(isoStr) {
        if (!isoStr) return '';
        const m = String(isoStr).match(/^(\d{4})-(\d{2})-(\d{2})/);
        return m ? `${m[3]}.${m[2]}.${m[1]}` : escapeHtml(isoStr);
    }

    /** Convert any accepted date format to YYYY-MM-DD for the backend. */
    function normalizeDateToISO(val) {
        if (!val) return '';
        const v = val.trim();
        const fmts = [
            { re: /^(\d{2})\.(\d{2})\.(\d{4})$/, d: 1, m: 2, y: 3 },
            { re: /^(\d{2})\/(\d{2})\/(\d{4})$/, d: 1, m: 2, y: 3 },
            { re: /^(\d{4})-(\d{2})-(\d{2})$/, y: 1, m: 2, d: 3 },
        ];
        for (const f of fmts) {
            const mm = v.match(f.re);
            if (mm) {
                const yyyy = mm[f.y];
                const mo = String(mm[f.m]).padStart(2, '0');
                const dd = String(mm[f.d]).padStart(2, '0');
                return `${yyyy}-${mo}-${dd}`;
            }
        }
        return v; // fallback
    }

    function checkWelcomeModal() {
        const username = localStorage.getItem('addressBookUsername');
        if (!username) {
            const welcomeModal = document.getElementById('welcomeModal');
            const saveBtn = document.getElementById('saveWelcomeBtn');
            const nameInput = document.getElementById('welcomeName');

            if (!welcomeModal || !saveBtn || !nameInput) return;

            welcomeModal.style.display = 'block';
            nameInput.focus();

            saveBtn.addEventListener('click', () => {
                const val = nameInput.value.trim();
                if (val) {
                    localStorage.setItem('addressBookUsername', val);
                    welcomeModal.style.display = 'none';
                } else {
                    nameInput.classList.add('input-invalid');
                }
            });

            nameInput.addEventListener('keydown', (e) => {
                if (e.key === 'Enter') saveBtn.click();
            });
            nameInput.addEventListener('input', () => nameInput.classList.remove('input-invalid'));
        }
    }

    // =========================================================================
    // PHASE 6: COLUMN-LEVEL FILTERS CORE
    // =========================================================================

    const filterPopoversContainer = document.getElementById('filterPopoversContainer');
    const filterSummaryBar = document.getElementById('filterSummaryBar');
    let activePopover = null;

    const ALL_MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];

    // Close popovers if clicked outside
    document.addEventListener('click', (e) => {
        if (!activePopover) return;
        const clickedInsidePopover = e.target.closest('.filter-popover');
        const clickedFilterIcon = e.target.closest('.filter-icon');

        if (!clickedInsidePopover && !clickedFilterIcon) {
            closeActivePopover();
        }
    });

    function closeActivePopover() {
        if (activePopover) {
            activePopover.classList.remove('show');
            activePopover = null;
        }
    }

    // Stop sorting from triggering when clicking on the wrapper or icon inside sortable th
    document.querySelectorAll('.filter-icon').forEach(icon => {
        icon.addEventListener('click', (e) => {
            e.stopPropagation(); // prevent sort trigger
            const type = icon.dataset.filter;

            // Toggle
            if (activePopover && activePopover.dataset.type === type) {
                closeActivePopover();
                return;
            }

            closeActivePopover();

            // Ensure popover element exists
            let popover = document.getElementById(`filter-popover-${type}`);
            if (!popover) {
                popover = createPopoverElement(type);
                if (filterPopoversContainer) filterPopoversContainer.appendChild(popover);
                updateFilterUI();
            }

            // Position it relative to the icon (clamped on-screen)
            const rect = icon.getBoundingClientRect();
            const popoverWidth = 260;
            const padding = 10;
            const viewportLeft = window.scrollX;
            const viewportRight = window.scrollX + window.innerWidth;

            popover.style.top = `${rect.bottom + window.scrollY + 8}px`;

            let leftPos = rect.left + window.scrollX - (popoverWidth - 40);
            if (leftPos < viewportLeft + padding) leftPos = viewportLeft + padding;
            if (leftPos + popoverWidth > viewportRight - padding) leftPos = (viewportRight - padding) - popoverWidth;

            popover.style.left = `${leftPos}px`;

            popover.classList.add('show');
            activePopover = popover;
        });
    });

    function createPopoverElement(type) {
        const popover = document.createElement('div');
        popover.className = 'filter-popover';
        popover.id = `filter-popover-${type}`;
        popover.dataset.type = type;

        const header = document.createElement('div');
        header.className = 'filter-popover-header';

        const title = document.createElement('span');
        title.textContent = `Filter by ${type.charAt(0).toUpperCase() + type.slice(1)}`;
        if (type === 'emails') title.textContent = 'Filter by Domain';
        if (type === 'birthday') title.textContent = 'Filter by Month';
        if (type === 'tags') title.textContent = 'Filter by Tags';

        const clearBtn = document.createElement('button');
        clearBtn.className = 'clear-btn';
        clearBtn.textContent = 'Clear';
        clearBtn.onclick = () => {
            filterState[type].clear();
            applyClientSideFilters();
            updateFilterUI();
        };

        header.appendChild(title);
        header.appendChild(clearBtn);

        const listContainer = document.createElement('div');
        listContainer.className = 'filter-popover-list';
        listContainer.id = `filter-list-${type}`;

        popover.appendChild(header);
        popover.appendChild(listContainer);

        return popover;
    }

    function getUniqueOptions(type) {
        const optionsMap = new Map(); // key -> { label, value, count }

        if (type === 'emails') {
            currentContactsData.forEach(c => {
                const emails = Array.isArray(c.emails) ? c.emails : [];
                emails.forEach(e => {
                    const domain = getEmailDomain(e);
                    if (!domain) return;
                    if (!optionsMap.has(domain)) {
                        optionsMap.set(domain, { label: domain, value: domain, count: 0 });
                    }
                    optionsMap.get(domain).count++;
                });
            });
            return Array.from(optionsMap.values()).sort((a, b) => a.label.localeCompare(b.label));
        }

        if (type === 'birthday') {
            // Initiate all months, then populate counts
            ALL_MONTHS.forEach((m, idx) => {
                optionsMap.set(String(idx + 1), { label: m, value: String(idx + 1), count: 0 });
            });

            currentContactsData.forEach(c => {
                if (c.birthday) {
                    const monthStr = getBirthMonthFromISO(c.birthday);
                    if (monthStr && optionsMap.has(monthStr)) optionsMap.get(monthStr).count++;
                }
            });

            // Show all months with >0 birthdays, maintain chrono order
            return Array.from(optionsMap.values()).filter(o => o.count > 0);
        }

        if (type === 'tags') {
            currentContactsData.forEach(c => {
                const tags = Array.isArray(c.tags) ? c.tags : [];
                tags.forEach(t => {
                    const tag = safeStr(t);
                    if (!tag) return;
                    if (!optionsMap.has(tag)) {
                        optionsMap.set(tag, { label: tag, value: tag, count: 0 });
                    }
                    optionsMap.get(tag).count++;
                });
            });
            return Array.from(optionsMap.values()).sort((a, b) => a.label.localeCompare(b.label));
        }

        return [];
    }

    // Called after fetching data AND after checking/unchecking a filter box
    function updateFilterUI() {
        ['emails', 'birthday', 'tags'].forEach(type => {
            // Update the icon active state in the table header
            const icon = document.querySelector(`.filter-icon[data-filter="${type}"]`);
            if (icon) {
                if (filterState[type].size > 0) icon.classList.add('active');
                else icon.classList.remove('active');
            }

            // Update popover contents if the element exists
            const popoverList = document.getElementById(`filter-list-${type}`);
            if (popoverList) {
                popoverList.innerHTML = '';
                const options = getUniqueOptions(type);

                if (options.length === 0) {
                    popoverList.innerHTML = '<div class="filter-popover-empty">No options available</div>';
                } else {
                    options.forEach(opt => {
                        const item = document.createElement('label');
                        item.className = 'filter-popover-item';

                        const cb = document.createElement('input');
                        cb.type = 'checkbox';
                        cb.value = opt.value;
                        cb.checked = filterState[type].has(opt.value);

                        cb.addEventListener('change', (ev) => {
                            if (ev.target.checked) filterState[type].add(opt.value);
                            else filterState[type].delete(opt.value);

                            applyClientSideFilters();
                            updateFilterUI();
                        });

                        const labelSpan = document.createElement('span');
                        labelSpan.className = 'filter-popover-item-label';
                        labelSpan.textContent = opt.label;

                        const countSpan = document.createElement('span');
                        countSpan.className = 'filter-popover-item-count';
                        countSpan.textContent = String(opt.count);

                        item.appendChild(cb);
                        item.appendChild(labelSpan);
                        item.appendChild(countSpan);
                        popoverList.appendChild(item);
                    });
                }
            }
        });

        renderSummaryBar();
    }

    function renderSummaryBar() {
        // ✅ Guard: page might not have this element
        if (!filterSummaryBar) return;

        filterSummaryBar.innerHTML = '';
        let hasFilters = false;

        const addChip = (type, value, label) => {
            const chip = document.createElement('div');
            chip.className = 'filter-chip';
            chip.textContent = label;

            const remove = document.createElement('span');
            remove.className = 'filter-chip-remove';
            remove.title = 'Remove filter';
            remove.innerHTML = '&times;';
            remove.onclick = () => {
                filterState[type].delete(value);
                applyClientSideFilters();
                updateFilterUI();
            };

            chip.appendChild(remove);
            filterSummaryBar.appendChild(chip);
            hasFilters = true;
        };

        // Render chips for active filters
        filterState.emails.forEach(val => addChip('emails', val, val));

        filterState.birthday.forEach(val => {
            const monthName = ALL_MONTHS[parseInt(val, 10) - 1];
            addChip('birthday', val, monthName);
        });

        filterState.tags.forEach(val => addChip('tags', val, val));

        if (hasFilters) {
            const clearAll = document.createElement('div');
            clearAll.className = 'filter-summary-clear-all';
            clearAll.textContent = 'Clear filters';
            clearAll.onclick = () => {
                filterState.emails.clear();
                filterState.birthday.clear();
                filterState.tags.clear();
                applyClientSideFilters();
                updateFilterUI();
            };
            filterSummaryBar.appendChild(clearAll);
            filterSummaryBar.style.display = 'flex';
        } else {
            filterSummaryBar.style.display = 'none';
        }
    }
});