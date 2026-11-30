document.addEventListener('DOMContentLoaded', () => {
    const csrfToken = document.querySelector('meta[name="csrf-token"]')?.getAttribute('content') || '';

    // Mobile navbar toggle
    const mobileMenuBtn = document.getElementById('mobile-menu-btn');
    const mobileMenu = document.getElementById('mobile-menu');
    if (mobileMenuBtn && mobileMenu) {
        mobileMenuBtn.addEventListener('click', () => mobileMenu.classList.toggle('hidden'));
    }

    // Dismissible flash alerts
    document.querySelectorAll('[data-dismiss-alert]').forEach((btn) => {
        btn.addEventListener('click', () => btn.closest('[data-alert]')?.remove());
    });

    // AJAX upvote buttons (challenges & solutions)
    document.querySelectorAll('form[data-ajax-vote]').forEach((form) => {
        form.addEventListener('submit', async (event) => {
            event.preventDefault();
            const button = form.querySelector('button[type="submit"]');
            const countSpan = form.querySelector('[data-vote-count]');
            if (!button || !countSpan) return form.submit();

            try {
                const response = await fetch(form.action, {
                    method: 'POST',
                    headers: {
                        'X-Requested-With': 'XMLHttpRequest',
                        'X-CSRFToken': csrfToken || form.querySelector('input[name="csrfmiddlewaretoken"]')?.value || '',
                    },
                });
                if (response.redirected) {
                    window.location.href = response.url;
                    return;
                }
                if (!response.ok) return form.submit();
                const data = await response.json();
                countSpan.textContent = data.vote_count;
                if (data.voted) {
                    button.classList.remove('bg-white', 'text-slate-600', 'border-slate-200', 'hover:bg-slate-50');
                    button.classList.add('bg-emerald-600', 'text-white', 'border-emerald-600', 'hover:bg-emerald-700');
                } else {
                    button.classList.remove('bg-emerald-600', 'text-white', 'border-emerald-600', 'hover:bg-emerald-700');
                    button.classList.add('bg-white', 'text-slate-600', 'border-slate-200', 'hover:bg-slate-50');
                }
            } catch {
                form.submit();
            }
        });
    });

    // AJAX bookmark buttons
    document.querySelectorAll('form[data-ajax-bookmark]').forEach((form) => {
        form.addEventListener('submit', async (event) => {
            event.preventDefault();
            const button = form.querySelector('button[type="submit"]');
            if (!button) return form.submit();

            try {
                const response = await fetch(form.action, {
                    method: 'POST',
                    headers: {
                        'X-Requested-With': 'XMLHttpRequest',
                        'X-CSRFToken': csrfToken || form.querySelector('input[name="csrfmiddlewaretoken"]')?.value || '',
                    },
                });
                if (response.redirected) {
                    window.location.href = response.url;
                    return;
                }
                if (!response.ok) return form.submit();
                const data = await response.json();
                const icon = button.querySelector('svg');
                if (data.saved) {
                    button.classList.remove('text-slate-400', 'border-slate-200', 'bg-white');
                    button.classList.add('text-amber-600', 'border-amber-200', 'bg-amber-50');
                    if (icon) icon.setAttribute('fill', 'currentColor');
                } else {
                    button.classList.remove('text-amber-600', 'border-amber-200', 'bg-amber-50');
                    button.classList.add('text-slate-400', 'border-slate-200', 'bg-white');
                    if (icon) icon.setAttribute('fill', 'none');
                }
            } catch {
                form.submit();
            }
        });
    });

    // Interactive Tabs (used on Challenge Detail)
    const tabGroups = document.querySelectorAll('[data-tab-group]');
    tabGroups.forEach((group) => {
        const buttons = group.querySelectorAll('[data-tab-target]');
        const panels = group.querySelectorAll('[data-tab-panel]');
        const activateTab = (targetId) => {
            buttons.forEach((btn) => {
                const isActive = btn.getAttribute('data-tab-target') === targetId;
                btn.classList.toggle('bg-slate-900', isActive);
                btn.classList.toggle('text-white', isActive);
                btn.classList.toggle('text-slate-600', !isActive);
                btn.classList.toggle('hover:bg-slate-100', !isActive);
            });
            panels.forEach((panel) => {
                panel.classList.toggle('hidden', panel.id !== targetId);
            });
        };
        buttons.forEach((btn) => {
            btn.addEventListener('click', () => activateTab(btn.getAttribute('data-tab-target')));
        });
    });

    // Quick Search Command Palette (Ctrl+K / Cmd+K)
    const modal = document.getElementById('quick-search-modal');
    const searchInput = document.getElementById('quick-search-input');
    const resultsBox = document.getElementById('quick-search-results');

    const openSearchModal = () => {
        if (!modal) return;
        modal.classList.remove('hidden');
        setTimeout(() => searchInput?.focus(), 40);
    };
    const closeSearchModal = () => {
        if (!modal) return;
        modal.classList.add('hidden');
    };

    document.querySelectorAll('[data-open-search]').forEach((btn) => {
        btn.addEventListener('click', openSearchModal);
    });
    document.querySelectorAll('[data-close-search]').forEach((btn) => {
        btn.addEventListener('click', closeSearchModal);
    });
    document.addEventListener('keydown', (e) => {
        if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
            e.preventDefault();
            modal?.classList.contains('hidden') ? openSearchModal() : closeSearchModal();
        } else if (e.key === 'Escape') {
            closeSearchModal();
            document.getElementById('pledge-modal')?.classList.add('hidden');
        }
    });

    let debounceTimer;
    if (searchInput && resultsBox) {
        searchInput.addEventListener('input', () => {
            clearTimeout(debounceTimer);
            const q = searchInput.value.trim();
            if (q.length < 2) {
                resultsBox.innerHTML = '<p class="px-4 py-6 text-center text-xs text-slate-400">Type at least 2 characters to search challenges, universities, and partnerships.</p>';
                return;
            }
            debounceTimer = setTimeout(async () => {
                try {
                    const res = await fetch(`/api/quick-search/?q=${encodeURIComponent(q)}`);
                    const data = await res.json();
                    if (!data.results.length) {
                        resultsBox.innerHTML = '<p class="px-4 py-6 text-center text-xs text-slate-400">No matches found.</p>';
                        return;
                    }
                    resultsBox.innerHTML = data.results.map((item) => `
                        <a href="${item.url}" class="flex items-center justify-between gap-3 rounded-xl px-3.5 py-2.5 transition hover:bg-emerald-50/70">
                            <div class="min-w-0">
                                <div class="truncate text-sm font-semibold text-slate-900">${item.title}</div>
                                <div class="truncate text-xs text-slate-500">${item.subtitle}</div>
                            </div>
                            <span class="shrink-0 rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-bold text-slate-600">${item.type}</span>
                        </a>
                    `).join('');
                } catch {
                    resultsBox.innerHTML = '<p class="px-4 py-6 text-center text-xs text-rose-500">Search temporarily unavailable.</p>';
                }
            }, 180);
        });
    }

    // Pledge modal open/close
    document.querySelectorAll('[data-open-pledge]').forEach((btn) => {
        btn.addEventListener('click', () => document.getElementById('pledge-modal')?.classList.remove('hidden'));
    });
    document.querySelectorAll('[data-close-pledge]').forEach((btn) => {
        btn.addEventListener('click', () => document.getElementById('pledge-modal')?.classList.add('hidden'));
    });

    // ── CivicBridge AI Copilot (Drawer + Studio) ──
    const renderAiMessage = (container, text, isUser = false, cards = [], engine = '') => {
        if (!container) return;
        const wrap = document.createElement('div');
        wrap.className = isUser ? 'flex justify-end' : 'flex items-start gap-2.5';

        const escaped = String(text || '')
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            .replace(/\n/g, '<br>');

        if (isUser) {
            wrap.innerHTML = `<div class="max-w-[82%] rounded-2xl rounded-tr-sm bg-emerald-600 px-4 py-2.5 text-xs sm:text-sm font-medium text-white shadow-sm">${escaped}</div>`;
        } else {
            const cardsHtml = (cards || []).map((c) => `
                <a href="${c.url}" class="mt-2 block rounded-xl border border-slate-200 bg-slate-50/80 p-2.5 transition hover:border-emerald-300 hover:bg-emerald-50/40">
                    <div class="flex items-center justify-between gap-2">
                        <span class="truncate text-xs font-bold text-slate-900">${c.title}</span>
                        <span class="shrink-0 rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-bold text-emerald-700">${c.kind}</span>
                    </div>
                    <div class="mt-0.5 truncate text-[11px] text-slate-500">${c.meta}</div>
                </a>
            `).join('');
            const engineBadge = engine ? `<div class="mt-2 text-[10px] font-bold text-slate-400">Powered by ${engine}</div>` : '';
            wrap.innerHTML = `
                <span class="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-violet-600 text-[10px] font-bold text-white">AI</span>
                <div class="max-w-[85%] rounded-2xl rounded-tl-sm border border-slate-200/80 bg-white p-3.5 text-xs sm:text-sm leading-relaxed text-slate-700 shadow-sm">
                    <div>${escaped}</div>
                    ${cardsHtml}
                    ${engineBadge}
                </div>
            `;
        }
        container.appendChild(wrap);
        container.scrollTop = container.scrollHeight;
    };

    const sendAiQuery = async (message, container) => {
        if (!message.trim() || !container) return;
        renderAiMessage(container, message, true);
        const provider = document.getElementById('ai-studio-provider')?.value || 'auto';
        try {
            const res = await fetch('/api/ai-agent/chat/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrfToken,
                },
                body: JSON.stringify({ message, provider }),
            });
            if (!res.ok) throw new Error('AI request failed');
            const data = await res.json();
            renderAiMessage(container, data.reply, false, data.cards || [], data.engine || '');
        } catch {
            renderAiMessage(container, 'Sorry, CivicBridge AI could not respond right now. Please try again.', false);
        }
    };

    // Studio chat
    const studioForm = document.getElementById('ai-studio-form');
    const studioInput = document.getElementById('ai-studio-input');
    const studioBox = document.getElementById('ai-studio-messages');
    if (studioForm && studioInput && studioBox) {
        studioForm.addEventListener('submit', (e) => {
            e.preventDefault();
            const q = studioInput.value.trim();
            if (!q) return;
            studioInput.value = '';
            sendAiQuery(q, studioBox);
        });
        document.querySelectorAll('[data-ai-studio-prompt]').forEach((btn) => {
            btn.addEventListener('click', () => {
                sendAiQuery(btn.getAttribute('data-ai-studio-prompt'), studioBox);
            });
        });
    }

    // Floating Drawer widget
    const drawer = document.getElementById('ai-copilot-drawer');
    const drawerToggle = document.getElementById('ai-copilot-toggle');
    const drawerClose = document.getElementById('ai-copilot-close');
    const drawerForm = document.getElementById('ai-drawer-form');
    const drawerInput = document.getElementById('ai-drawer-input');
    const drawerBox = document.getElementById('ai-drawer-messages');
    if (drawer && drawerToggle) {
        drawerToggle.addEventListener('click', () => {
            drawer.classList.toggle('hidden');
            if (!drawer.classList.contains('hidden')) setTimeout(() => drawerInput?.focus(), 50);
        });
        drawerClose?.addEventListener('click', () => drawer.classList.add('hidden'));
    }
    if (drawerForm && drawerInput && drawerBox) {
        drawerForm.addEventListener('submit', (e) => {
            e.preventDefault();
            const q = drawerInput.value.trim();
            if (!q) return;
            drawerInput.value = '';
            sendAiQuery(q, drawerBox);
        });
        document.querySelectorAll('[data-ai-drawer-prompt]').forEach((btn) => {
            btn.addEventListener('click', () => {
                sendAiQuery(btn.getAttribute('data-ai-drawer-prompt'), drawerBox);
            });
        });
    }

    // AI Challenge Drafter button (challenge_form.html)
    const draftChallengeBtn = document.getElementById('ai-draft-challenge-btn');
    if (draftChallengeBtn) {
        draftChallengeBtn.addEventListener('click', async () => {
            const titleEl = document.getElementById('id_title');
            const catEl = document.getElementById('id_category');
            const locEl = document.getElementById('id_location');
            const statusEl = document.getElementById('ai-draft-challenge-status');
            const originalText = draftChallengeBtn.textContent;
            draftChallengeBtn.disabled = true;
            draftChallengeBtn.textContent = 'Drafting with AI...';
            try {
                const catText = catEl && catEl.selectedIndex >= 0 ? catEl.options[catEl.selectedIndex].text : '';
                const res = await fetch('/api/ai-agent/draft-challenge/', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken },
                    body: JSON.stringify({
                        title: titleEl?.value || '',
                        category: catText,
                        location: locEl?.value || '',
                    }),
                });
                const data = await res.json();
                if (document.getElementById('id_summary')) document.getElementById('id_summary').value = data.summary || '';
                if (document.getElementById('id_problem_statement')) document.getElementById('id_problem_statement').value = data.problem_statement || '';
                if (document.getElementById('id_impact_metrics')) document.getElementById('id_impact_metrics').value = data.impact_metrics || '';
                if (document.getElementById('id_tags')) document.getElementById('id_tags').value = data.tags || '';
                if (statusEl) statusEl.textContent = 'AI draft applied — review and customize before publishing.';
            } catch {
                if (statusEl) statusEl.textContent = 'Could not generate AI draft right now.';
            } finally {
                draftChallengeBtn.disabled = false;
                draftChallengeBtn.textContent = originalText;
            }
        });
    }

    // AI Solution Copilot button (solution_form.html)
    const draftSolutionBtn = document.getElementById('ai-draft-solution-btn');
    if (draftSolutionBtn) {
        draftSolutionBtn.addEventListener('click', async () => {
            const slug = draftSolutionBtn.getAttribute('data-challenge-slug');
            const statusEl = document.getElementById('ai-draft-solution-status');
            const originalText = draftSolutionBtn.textContent;
            draftSolutionBtn.disabled = true;
            draftSolutionBtn.textContent = 'Generating Proposal...';
            try {
                const res = await fetch(`/api/ai-agent/draft-solution/${encodeURIComponent(slug)}/`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken },
                });
                const data = await res.json();
                if (document.getElementById('id_title') && !document.getElementById('id_title').value) {
                    document.getElementById('id_title').value = data.title || '';
                }
                if (document.getElementById('id_approach_summary')) document.getElementById('id_approach_summary').value = data.approach_summary || '';
                if (document.getElementById('id_methodology')) document.getElementById('id_methodology').value = data.methodology || '';
                if (document.getElementById('id_expected_timeline')) document.getElementById('id_expected_timeline').value = data.expected_timeline || '';
                if (document.getElementById('id_trl_level')) document.getElementById('id_trl_level').value = data.trl_level || 5;
                if (statusEl) statusEl.textContent = 'AI proposal draft ready — refine details to match your lab/team.';
            } catch {
                if (statusEl) statusEl.textContent = 'Could not generate AI proposal right now.';
            } finally {
                draftSolutionBtn.disabled = false;
                draftSolutionBtn.textContent = originalText;
            }
        });
    }

    // AI Feasibility & Risk Analyzer (challenge_detail.html)
    const analyzeBtn = document.getElementById('ai-analyze-challenge-btn');
    const analyzeBox = document.getElementById('ai-feasibility-result');
    if (analyzeBtn && analyzeBox) {
        analyzeBtn.addEventListener('click', async () => {
            const slug = analyzeBtn.getAttribute('data-challenge-slug');
            const orig = analyzeBtn.textContent;
            analyzeBtn.disabled = true;
            analyzeBtn.textContent = 'Analyzing...';
            try {
                const res = await fetch(`/api/ai-agent/analyze-challenge/${encodeURIComponent(slug)}/`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken },
                    body: JSON.stringify({}),
                });
                const d = await res.json();
                analyzeBox.classList.remove('hidden');
                analyzeBox.innerHTML = `
                    <div class="font-extrabold text-violet-700">${d.domain} &middot; <span class="text-slate-400 font-semibold">${d.engine}</span></div>
                    <p class="mt-1.5"><strong>Readiness:</strong> ${d.readiness_note}</p>
                    <p class="mt-1"><strong>Skills Needed:</strong> ${d.skills_needed}</p>
                    <p class="mt-1 text-amber-700"><strong>Key Risk:</strong> ${d.key_risk}</p>
                    <p class="mt-1 text-emerald-700"><strong>Mitigation:</strong> ${d.mitigation}</p>
                `;
            } catch {
                analyzeBox.classList.remove('hidden');
                analyzeBox.textContent = 'Could not run AI feasibility analysis right now.';
            } finally {
                analyzeBtn.disabled = false;
                analyzeBtn.textContent = orig;
            }
        });
    }

    // AI Milestone Suggester (partnership_detail.html)
    const suggestMilestonesBtn = document.getElementById('ai-suggest-milestones-btn');
    const milestonesBox = document.getElementById('ai-milestones-box');
    if (suggestMilestonesBtn && milestonesBox) {
        suggestMilestonesBtn.addEventListener('click', async () => {
            const pk = suggestMilestonesBtn.getAttribute('data-partnership-id');
            const orig = suggestMilestonesBtn.textContent;
            suggestMilestonesBtn.disabled = true;
            suggestMilestonesBtn.textContent = 'Generating...';
            try {
                const res = await fetch(`/api/ai-agent/generate-milestones/${pk}/`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken },
                    body: JSON.stringify({}),
                });
                const d = await res.json();
                milestonesBox.classList.remove('hidden');
                milestonesBox.innerHTML = `<div class="font-bold text-emerald-700">Click any suggestion to fill the form (${d.engine}):</div>` +
                    (d.milestones || []).map((m, idx) => `
                        <button type="button" data-fill-ms="${idx}" class="block w-full rounded-xl border border-emerald-200 bg-white p-2.5 text-left transition hover:border-emerald-400">
                            <div class="font-bold text-slate-900">${m.title}</div>
                            <div class="mt-0.5 text-[11px] text-slate-500">${m.description}</div>
                        </button>
                    `).join('');
                milestonesBox.querySelectorAll('[data-fill-ms]').forEach((btn) => {
                    btn.addEventListener('click', () => {
                        const item = d.milestones[Number(btn.getAttribute('data-fill-ms'))];
                        if (document.getElementById('id_title')) document.getElementById('id_title').value = item.title;
                        if (document.getElementById('id_description')) document.getElementById('id_description').value = item.description;
                    });
                });
            } catch {
                milestonesBox.classList.remove('hidden');
                milestonesBox.textContent = 'Could not generate milestones right now.';
            } finally {
                suggestMilestonesBtn.disabled = false;
                suggestMilestonesBtn.textContent = orig;
            }
        });
    }
});
