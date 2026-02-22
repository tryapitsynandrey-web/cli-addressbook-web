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

    checkWelcomeModal();
    loadContacts();

    // Setup input listeners for real-time validation
    const validators = {
        'Name': { required: true, regex: /^[A-Za-z\s\-]+$/, msgType: 'language' },
        'Phones': { required: false, split: true, regex: /^\+(380\d{9}|1\d{10}|44\d{10}|[34]\d{8,14})$/, msgType: 'phone' },
        'Emails': { required: false, split: true, regex: /^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-]{2,24}$/, msgType: 'email' },
        'Birthday': { required: false, custom: (val) => {
            // Accept DD.MM.YYYY, DD/MM/YYYY, or YYYY-MM-DD
            const fmts = [
                { re: /^(\d{2})\.(\d{2})\.(\d{4})$/, d: 1, m: 2, y: 3 },
                { re: /^(\d{2})\/(\d{2})\/(\d{4})$/, d: 1, m: 2, y: 3 },
                { re: /^(\d{4})-(\d{2})-(\d{2})$/, y: 1, m: 2, d: 3 },
            ];
            for (const f of fmts) {
                const m = val.match(f.re);
                if (m) {
                    const yr = parseInt(m[f.y]), mo = parseInt(m[f.m]), dy = parseInt(m[f.d]);
                    const dt = new Date(yr, mo - 1, dy);
                    if (isNaN(dt) || yr < 1900 || dt > new Date()) return false;
                    if (dt.getFullYear() !== yr || dt.getMonth() !== mo - 1 || dt.getDate() !== dy) return false;
                    return true;
                }
            }
            return false;
        }, msgType: 'birthday' },
        'Tags': { required: false, split: true, regex: /^[A-Za-z0-9\s\-]+$/, msgType: 'language' },
        'Notes': { required: false, split: true, regex: /^[A-Za-z0-9\s\-\.,!?\'\"()]+$/, msgType: 'language' }
    };

    function validateField(suffix, showUI = true) {
        const input = document.getElementById('contact' + suffix);
        const rules = validators[suffix];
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
            if (!isValid) {
                if (!input.classList.contains('input-invalid') || document.getElementById('error-' + suffix.toLowerCase()).innerText === '') {
                    setInlineError('contact' + suffix, 'error-' + suffix.toLowerCase(), notifier.getMessage(rules.msgType));
                }
            } else {
                input.classList.remove('input-invalid');
                const errDiv = document.getElementById('error-' + suffix.toLowerCase());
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
        if(el) {
            el.addEventListener('input', () => { validateField(suffix, true); checkFormValidity(); });
            el.addEventListener('blur', () => { validateField(suffix, true); checkFormValidity(); });
        }
    });

    // Events
    searchInput.addEventListener('input', (e) => {
        currentSearch = e.target.value;
        loadContacts();
    });

    // Hotkeys (Phase 7 - Polish)
    window.addEventListener('keydown', (e) => {
        if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
            e.preventDefault();
            searchInput.focus();
        }
    });

    tableHeaders.forEach(th => {
        th.addEventListener('click', () => {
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

    addContactBtn.addEventListener('click', () => openModal());

    closeButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            contactModal.style.display = 'none';
            exportModal.style.display = 'none';
            importModal.style.display = 'none';
            clearInlineErrors();
            resetImportState();
        });
    });
    
    cancelContactBtn.addEventListener('click', () => {
        contactModal.style.display = 'none';
        clearInlineErrors();
    });

    window.addEventListener('click', (e) => {
        // Only close Export/Import on outside click (Phase 3 constraint - don't lose data)
        if (e.target == exportModal) exportModal.style.display = 'none';
        if (e.target == importModal) { importModal.style.display = 'none'; resetImportState(); }
    });
    
    window.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            contactModal.style.display = 'none';
            exportModal.style.display = 'none';
            if(importModal.style.display === 'block') { importModal.style.display = 'none'; resetImportState(); }
            clearInlineErrors();
        }
    });

    contactForm.addEventListener('submit', (e) => {
        e.preventDefault();
        saveContact();
    });

    // UX EXPORT MODAL LOGIC (PHASE 3)
    exportBtn.addEventListener('click', () => {
        exportModal.style.display = 'block';
    });

    executeExportBtn.addEventListener('click', async () => {
        const format = document.getElementById('exportFormat').value;
        const confirmed = await showConfirm('Confirm Export', 'This will download your current contacts as a ' + format.toUpperCase() + ' file. Proceed?');
        if (!confirmed) return;
        
        window.location.href = `/api/export?format=${format}`;
        exportModal.style.display = 'none';
    });

    // UX IMPORT MODAL LOGIC (PHASE 4)
    importBtn.addEventListener('click', () => {
        resetImportState();
        importModal.style.display = 'block';
    });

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

    function handleFileUpload(file) {
        pendingImportFile = file;
        const ext = file.name.split('.').pop().toLowerCase();
        
        // Fast UI spoof for format before full server ingest parsing (which happens at execute)
        previewFormat.innerText = ext.toUpperCase();
        previewCount.innerText = "Ready to merge";
        importPreview.style.display = 'block';
        executeImportBtn.disabled = false;
    }

    function resetImportState() {
        pendingImportFile = null;
        importFileInput.value = '';
        importPreview.style.display = 'none';
        executeImportBtn.disabled = true;
        dragDropZone.style.borderColor = 'var(--border)';
        dragDropZone.style.background = 'transparent';
    }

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
            const res = await fetch('/api/import', {
                method: 'POST',
                body: formData
            });
            const data = await res.json();
            
            importModal.style.display = 'none';
            resetImportState();
            
            if(data.status === 'success') { 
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
            importModal.style.display = 'none';
            showToast('Failed to upload or parse data appropriately.', 'error');
        } finally {
            executeImportBtn.innerHTML = origText;
            executeImportBtn.disabled = false;
        }
    });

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
        if(type === 'success') icon = '✅';
        if(type === 'error') icon = '❌';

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
            document.getElementById('confirmTitle').innerText = title;
            document.getElementById('confirmMessage').innerText = message;
            
            const yesBtn = document.getElementById('confirmYesBtn');
            const noBtn = document.getElementById('confirmNoBtn');
            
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
    }

    function loadContacts() {
        let url = '/api/contacts?';
        if (currentSearch) url += `q=${encodeURIComponent(currentSearch)}&`;
        if (currentSort) url += `sort=${currentSort}&desc=${currentDesc}&`;

        fetch(url)
            .then(res => res.json())
            .then(data => renderTable(data));
    }

    function renderTable(records) {
        const tbody = document.querySelector('#contactsTable tbody');
        tbody.innerHTML = '';
        
        if (records.length === 0) {
            tbody.innerHTML = '<tr><td colspan="8" style="text-align:center;padding:3rem;color:var(--text-muted);">No contacts found. Add one above!</td></tr>';
            return;
        }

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
            const notesStr = escapeHtml(r.notes.join('; '));
            const notesCell = `
                <div class="notes-text">${notesStr || '<span style="color:var(--text-muted)">—</span>'}</div>
                ${notesStr.length > 80 ? '<span class="notes-more" onclick="this.previousElementSibling.style[\'webkitLineClamp\']=\'unset\';this.style.display=\'none\';">Read more</span>' : ''}
            `;

            tr.innerHTML = `
                <td><strong>${escapeHtml(r.name)}</strong></td>
                <td>${escapeHtml(r.phones.join(', ')) || '<span style="color:var(--text-muted)">—</span>'}</td>
                <td>${escapeHtml(r.emails.join(', ')) || '<span style="color:var(--text-muted)">—</span>'}</td>
                <td>${r.birthday ? formatDateDisplay(r.birthday) : '<span style="color:var(--text-muted)">—</span>'}</td>
                <td>${bdayCell}</td>
                <td class="cell-tags">${r.tags.map(t => `<span class="tag">${escapeHtml(t)}</span>`).join('') || '<span style="color:var(--text-muted)">—</span>'}</td>
                <td class="cell-notes">${notesCell}</td>
                <td class="actions-cell">
                    <button class="btn btn-small btn-primary edit-btn" data-record='${JSON.stringify(r).replace(/'/g, "&apos;")}'>✏ Edit</button>
                    <button class="btn btn-small btn-danger delete-btn" data-name="${escapeHtml(r.name)}">🗑</button>
                </td>
            `;
            tbody.appendChild(tr);
        });

        document.querySelectorAll('.edit-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const record = JSON.parse(e.target.dataset.record);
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
        document.getElementById('modalTitle').innerText = record ? 'Edit Contact' : 'Add Contact';
        document.getElementById('originalName').value = record ? record.name : '';
        document.getElementById('contactName').value = record ? record.name : '';
        document.getElementById('contactPhones').value = record ? record.phones.join(', ') : '';
        document.getElementById('contactEmails').value = record ? record.emails.join(', ') : '';
        document.getElementById('contactBirthday').value = record ? formatDateDisplay(record.birthday || '') : '';
        document.getElementById('contactTags').value = record ? record.tags.join(', ') : '';
        document.getElementById('contactNotes').value = record ? record.notes.join(', ') : '';
        
        contactModal.style.display = 'block';
        
        // Ensure form validation block handles empty "Add Contact" vs populated "Edit Contact"
        Object.keys(validators).forEach(suffix => validateField(suffix, false));
        checkFormValidity();
    }

    function saveContact() {
        if (!checkFormValidity()) {
            Object.keys(validators).forEach(suffix => validateField(suffix, true));
            return;
        }
        clearInlineErrors();

        const originalName = document.getElementById('originalName').value;
        const nameInput = document.getElementById('contactName');
        const name = nameInput.value.trim();
        
        const phonesInput = document.getElementById('contactPhones');
        const phones = phonesInput.value.split(',').map(s=>s.trim()).filter(s=>s);

        const emailsInput = document.getElementById('contactEmails');
        const emails = emailsInput.value.split(',').map(s=>s.trim()).filter(s=>s);

        const birthdayInput = document.getElementById('contactBirthday');
        const birthdayRaw = birthdayInput.value.trim();
        // Normalize any accepted format to YYYY-MM-DD for the backend
        const birthday = normalizeDateToISO(birthdayRaw);

        const tagsInput = document.getElementById('contactTags');
        const tags = tagsInput.value.split(',').map(s=>s.trim()).filter(s=>s);

        const notes = document.getElementById('contactNotes').value.split(',').map(s=>s.trim()).filter(s=>s);

        const payload = { name, phones, emails, birthday, tags, notes };
        
        // Phase 3 constraint - Loading State on Save Button
        const saveBtn = document.getElementById('saveContactBtn');
        const origText = saveBtn.innerText;
        saveBtn.innerHTML = '<span class="loading-spinner"></span> Saving...';
        saveBtn.disabled = true;

        if (originalName) {
            fetch(`/api/contacts/${encodeURIComponent(originalName)}`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            }).then(res => res.json()).then(data => {
                if (data.status === 'success') { 
                    contactModal.style.display='none'; 
                    showToast(notifier.getMessage('success'), 'success');
                    loadContacts(); 
                }
                else {
                    const errType = notifier.interpretBackendError(data.message);
                    setInlineError('contactName', 'error-general', notifier.getMessage(errType));
                    showToast("Failed to update contact.", 'error');
                }
            }).catch(err => {
                setInlineError('contactName', 'error-general', notifier.getMessage('error'));
                showToast("Network Error.", 'error');
            }).finally(() => {
                saveBtn.innerHTML = origText;
                saveBtn.disabled = false;
            });
        } else {
            fetch(`/api/contacts`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ name })
            }).then(res => res.json()).then(data => {
                if (data.status === 'success') {
                    fetch(`/api/contacts/${encodeURIComponent(name)}`, {
                        method: 'PUT',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify(payload)
                    }).then(() => {
                        contactModal.style.display='none'; 
                        showToast(notifier.getMessage('success'), 'success');
                        loadContacts();
                    }).finally(() => {
                        saveBtn.innerHTML = origText;
                        saveBtn.disabled = false;
                    });
                } else {
                     const errType = notifier.interpretBackendError(data.message);
                     setInlineError('contactName', 'error-general', notifier.getMessage(errType));
                     showToast("Failed to create contact.", 'error');
                     saveBtn.innerHTML = origText;
                     saveBtn.disabled = false;
                }
            }).catch(err => {
                setInlineError('contactName', 'error-general', notifier.getMessage('error'));
                showToast("Network Error.", 'error');
                saveBtn.innerHTML = origText;
                saveBtn.disabled = false;
            });
        }
    }

    function deleteContact(name) {
        fetch(`/api/contacts/${encodeURIComponent(name)}`, {
            method: 'DELETE'
        }).then(res => res.json()).then(data => {
            if (data.status === 'success') { 
                showToast("Contact deleted forever.", 'success');
                loadContacts(); 
            } else { 
                showToast(notifier.getMessage(notifier.interpretBackendError(data.message)), 'error');
            }
        });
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
        const fmts = [
            { re: /^(\d{2})\.(\d{2})\.(\d{4})$/, d: 1, m: 2, y: 3 },
            { re: /^(\d{2})\/(\d{2})\/(\d{4})$/, d: 1, m: 2, y: 3 },
            { re: /^(\d{4})-(\d{2})-(\d{2})$/, y: 1, m: 2, d: 3 },
        ];
        for (const f of fmts) {
            const m = val.match(f.re);
            if (m) {
                return `${m[f.y]}-${String(m[f.m]).padStart(2,'0')}-${String(m[f.d]).padStart(2,'0')}`;
            }
        }
        return val; // fallback
    }

    function checkWelcomeModal() {
        const username = localStorage.getItem('addressBookUsername');
        if (!username) {
            const welcomeModal = document.getElementById('welcomeModal');
            const saveBtn = document.getElementById('saveWelcomeBtn');
            const nameInput = document.getElementById('welcomeName');
            
            welcomeModal.style.display = 'block';
            nameInput.focus();
            
            saveBtn.addEventListener('click', () => {
                const val = nameInput.value.trim();
                if (val) {
                    localStorage.setItem('addressBookUsername', val);
                    welcomeModal.style.display = 'none';
                    // Inline success handled without alerts
                } else {
                    nameInput.classList.add('input-invalid');
                }
            });
            nameInput.addEventListener('keydown', (e) => {
                if(e.key === 'Enter') saveBtn.click();
            });
            nameInput.addEventListener('input', () => nameInput.classList.remove('input-invalid'));
        }
    }
});
