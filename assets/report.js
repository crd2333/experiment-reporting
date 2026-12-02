/* Experiment Reporting — lightweight zero-dependency desktop interactions.
 * Declarative hooks (copy alongside report.css when any interactive hook is used):
 *   data-sync-row   : single-button synchronized playback + optional shared scrubber (no chase loop)
 *   data-tabs       : in-card / view-level tab switching
 *   data-deck       : left-sidebar discrete page switching + Left/Right keyboard navigation
 *   data-col-group  : checkbox column visibility toggles
 *   data-atlas      : card grid search/filter (auto-prunes empty options) + <dialog> prev/next viewer
 */
(() => {
  'use strict';

  const fmtTime = (sec) => {
    if (!Number.isFinite(sec) || sec < 0) return '0:00';
    const m = Math.floor(sec / 60);
    const s = Math.floor(sec % 60);
    return `${m}:${String(s).padStart(2, '0')}`;
  };

  const pauseVideosIn = (root) => {
    if (!root) return;
    root.querySelectorAll('video').forEach((v) => { if (!v.paused) v.pause(); });
  };

  /* 1. Synchronized video rows: align on play/scrub, then let videos play naturally (no 200ms chase loop). */
  function initSyncRows(scope = document) {
    scope.querySelectorAll('[data-sync-row]').forEach((row) => {
      if (row.dataset.syncBound) return;
      row.dataset.syncBound = '1';
      const playBtn = row.querySelector('[data-sync-play]');
      const scrub = row.querySelector('[data-sync-scrub]');
      const clock = row.querySelector('[data-sync-clock]');
      const visibleVideos = () =>
        Array.from(row.querySelectorAll('video')).filter((v) => !v.closest('[hidden]'));

      let raf = 0;
      const maxDur = () => Math.max(0, ...visibleVideos().map((v) => Number.isFinite(v.duration) ? v.duration : 0));

      const updateClock = () => {
        const vids = visibleVideos();
        const dur = maxDur();
        const cur = vids.length ? Math.min(dur || 0, vids[0].currentTime || 0) : 0;
        if (scrub) {
          if (dur > 0) scrub.max = String(dur);
          scrub.value = String(cur);
        }
        if (clock) clock.textContent = `${fmtTime(cur)} / ${fmtTime(dur)}`;
      };

      const stopTick = () => { if (raf) { cancelAnimationFrame(raf); raf = 0; } };
      const tick = () => {
        updateClock();
        if (visibleVideos().some((v) => !v.paused && !v.ended)) {
          raf = requestAnimationFrame(tick);
        } else {
          raf = 0;
          if (playBtn) {
            playBtn.setAttribute('aria-pressed', 'false');
            playBtn.textContent = playBtn.dataset.labelPlay || '一起播放';
          }
        }
      };

      row.querySelectorAll('video').forEach((v) => {
        v.addEventListener('loadedmetadata', updateClock);
        v.addEventListener('ended', updateClock);
      });

      if (playBtn) {
        playBtn.dataset.labelPlay = playBtn.textContent.trim() || '一起播放';
        const labelPause = playBtn.dataset.labelPause || '全部暂停';
        playBtn.addEventListener('click', () => {
          const vids = visibleVideos();
          if (!vids.length) return;
          const anyPlaying = vids.some((v) => !v.paused && !v.ended);
          if (anyPlaying) {
            vids.forEach((v) => v.pause());
            stopTick();
            playBtn.setAttribute('aria-pressed', 'false');
            playBtn.textContent = playBtn.dataset.labelPlay;
            return;
          }
          const dur = maxDur();
          const base = vids[0].ended || (dur > 0 && vids[0].currentTime >= dur - 0.15) ? 0 : vids[0].currentTime;
          vids.forEach((v) => {
            try {
              const cap = Number.isFinite(v.duration) ? Math.max(0, v.duration - 0.05) : base;
              v.currentTime = Math.min(base, cap);
            } catch (_) {}
          });
          vids.forEach((v) => v.play().catch(() => {}));
          playBtn.setAttribute('aria-pressed', 'true');
          playBtn.textContent = labelPause;
          stopTick();
          raf = requestAnimationFrame(tick);
        });
      }

      if (scrub) {
        scrub.addEventListener('input', () => {
          const t = Number(scrub.value) || 0;
          visibleVideos().forEach((v) => {
            try {
              const cap = Number.isFinite(v.duration) ? Math.max(0, v.duration - 0.05) : t;
              v.currentTime = Math.min(t, cap);
            } catch (_) {}
          });
          updateClock();
        });
      }

      updateClock();
    });
  }

  /* 2. In-card / view-level tabs */
  function initTabs(scope = document) {
    scope.querySelectorAll('[data-tabs]').forEach((root) => {
      if (root.dataset.tabsBound) return;
      root.dataset.tabsBound = '1';
      const buttons = Array.from(root.querySelectorAll(':scope [data-tab]'))
        .filter((el) => el.closest('[data-tabs]') === root);
      const panels = Array.from(root.querySelectorAll(':scope [data-tab-panel]'))
        .filter((el) => el.closest('[data-tabs]') === root);
      if (!buttons.length || !panels.length) return;

      const activate = (key) => {
        buttons.forEach((b) => {
          const on = b.dataset.tab === key;
          b.setAttribute('aria-selected', on ? 'true' : 'false');
          b.setAttribute('aria-pressed', on ? 'true' : 'false');
        });
        panels.forEach((p) => {
          const on = p.dataset.tabPanel === key;
          if (!on) pauseVideosIn(p);
          p.hidden = !on;
        });
      };

      buttons.forEach((b) => b.addEventListener('click', () => activate(b.dataset.tab)));
      const initial = buttons.find((b) => b.getAttribute('aria-selected') === 'true' || b.getAttribute('aria-pressed') === 'true') || buttons[0];
      activate(initial.dataset.tab);
    });
  }

  /* 3. Left-sidebar discrete page deck + Left/Right keyboard switching */
  function initDecks() {
    const decks = Array.from(document.querySelectorAll('[data-deck]'));
    decks.forEach((deck) => {
      const buttons = Array.from(deck.querySelectorAll('[data-deck-btn]'));
      const pages = Array.from(deck.querySelectorAll('[data-deck-page]'));
      const prevBtn = deck.querySelector('[data-deck-prev]');
      const nextBtn = deck.querySelector('[data-deck-next]');
      const posEl = deck.querySelector('[data-deck-pos]');
      if (!buttons.length || !pages.length) return;

      let idx = 0;
      const show = (nextIdx, pushHash = false) => {
        idx = Math.max(0, Math.min(pages.length - 1, nextIdx));
        const key = pages[idx].dataset.deckPage;
        buttons.forEach((b, i) => {
          if (i === idx) b.setAttribute('aria-current', 'page');
          else b.removeAttribute('aria-current');
        });
        pages.forEach((p, i) => {
          if (i !== idx) pauseVideosIn(p);
          p.hidden = i !== idx;
        });
        if (prevBtn) prevBtn.disabled = idx === 0;
        if (nextBtn) nextBtn.disabled = idx === pages.length - 1;
        if (posEl) posEl.textContent = `${idx + 1} / ${pages.length}`;
        if (pushHash && key) history.replaceState(null, '', `#${encodeURIComponent(key)}`);
      };

      buttons.forEach((b, i) => b.addEventListener('click', () => show(i, true)));
      if (prevBtn) prevBtn.addEventListener('click', () => show(idx - 1, true));
      if (nextBtn) nextBtn.addEventListener('click', () => show(idx + 1, true));

      deck._showIdx = (delta) => show(idx + delta, true);
      const hashKey = decodeURIComponent(location.hash.slice(1));
      const hashIdx = hashKey ? pages.findIndex((p) => p.dataset.deckPage === hashKey) : -1;
      show(hashIdx >= 0 ? hashIdx : 0, false);
    });

    if (decks.length === 1) {
      document.addEventListener('keydown', (e) => {
        if (document.querySelector('dialog[open]')) return;
        if (/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)) return;
        if (e.key === 'ArrowLeft') decks[0]._showIdx(-1);
        else if (e.key === 'ArrowRight') decks[0]._showIdx(1);
      });
    }
  }

  /* 4. Column visibility checkboxes */
  function initColToggles() {
    document.querySelectorAll('[data-col-group]').forEach((group) => {
      const inputs = Array.from(group.querySelectorAll('input[data-col-toggle]'));
      const apply = () => {
        inputs.forEach((inp) => {
          const key = inp.dataset.colToggle;
          const visible = inp.checked;
          group.querySelectorAll(`[data-col="${CSS.escape(key)}"]`).forEach((el) => {
            if (!visible) pauseVideosIn(el);
            el.hidden = !visible;
          });
        });
      };
      inputs.forEach((inp) => inp.addEventListener('change', apply));
      apply();
    });
  }

  /* 5. Atlas grid filter (auto-pruning zero-count options) + native <dialog> prev/next modal */
  function initAtlas() {
    document.querySelectorAll('[data-atlas]').forEach((root) => {
      const items = Array.from(root.querySelectorAll('[data-atlas-item]'));
      const searchInput = root.querySelector('[data-atlas-search]');
      const selects = Array.from(root.querySelectorAll('select[data-atlas-filter]'));
      const countEl = root.querySelector('[data-atlas-count]');
      const dialog = root.querySelector('dialog[data-atlas-dialog]');

      // Prune dead filter options with zero matching items
      selects.forEach((sel) => {
        const attr = sel.dataset.atlasFilter;
        const present = new Set(items.map((it) => it.dataset[attr] || '').filter(Boolean));
        Array.from(sel.options).forEach((opt) => {
          if (opt.value && !present.has(opt.value)) opt.remove();
        });
        if (sel.options.length <= 1) {
          const lbl = sel.closest('label');
          if (lbl) lbl.hidden = true;
        }
      });

      let visibleItems = items.slice();
      const applyFilter = () => {
        const kw = (searchInput ? searchInput.value : '').trim().toLowerCase();
        visibleItems = items.filter((it) => {
          if (kw && !(it.dataset.search || it.textContent).toLowerCase().includes(kw)) return false;
          for (const sel of selects) {
            const val = sel.value;
            if (val && (it.dataset[sel.dataset.atlasFilter] || '') !== val) return false;
          }
          return true;
        });
        const visSet = new Set(visibleItems);
        items.forEach((it) => { it.hidden = !visSet.has(it); });
        if (countEl) countEl.textContent = `${visibleItems.length} / ${items.length}`;
      };

      if (searchInput) searchInput.addEventListener('input', applyFilter);
      selects.forEach((sel) => sel.addEventListener('change', applyFilter));
      applyFilter();

      if (!dialog) return;
      const titleEl = dialog.querySelector('[data-modal-title]');
      const bodyEl = dialog.querySelector('[data-modal-body]');
      const prevBtn = dialog.querySelector('[data-modal-prev]');
      const nextBtn = dialog.querySelector('[data-modal-next]');
      const closeBtn = dialog.querySelector('[data-modal-close]');
      const posEl = dialog.querySelector('[data-modal-pos]');
      let curIdx = -1;

      const openAt = (i) => {
        if (!visibleItems.length) return;
        curIdx = Math.max(0, Math.min(visibleItems.length - 1, i));
        const item = visibleItems[curIdx];
        pauseVideosIn(bodyEl);
        if (titleEl) titleEl.textContent = item.dataset.title || item.querySelector('.atlas-card-title')?.textContent || '';
        const tpl = item.querySelector('template');
        if (bodyEl) {
          bodyEl.replaceChildren();
          if (tpl) bodyEl.appendChild(tpl.content.cloneNode(true));
        }
        if (prevBtn) prevBtn.disabled = curIdx <= 0;
        if (nextBtn) nextBtn.disabled = curIdx >= visibleItems.length - 1;
        if (posEl) posEl.textContent = `${curIdx + 1} / ${visibleItems.length}`;
        if (!dialog.open) dialog.showModal();
        if (bodyEl) {
          initSyncRows(bodyEl);
          initTabs(bodyEl);
        }
      };

      items.forEach((it) => {
        const trigger = it.querySelector('.atlas-card') || it;
        trigger.addEventListener('click', (e) => {
          e.preventDefault();
          const i = visibleItems.indexOf(it);
          if (i >= 0) openAt(i);
        });
      });

      if (prevBtn) prevBtn.addEventListener('click', () => openAt(curIdx - 1));
      if (nextBtn) nextBtn.addEventListener('click', () => openAt(curIdx + 1));
      if (closeBtn) closeBtn.addEventListener('click', () => dialog.close());
      dialog.addEventListener('close', () => pauseVideosIn(bodyEl));
      dialog.addEventListener('click', (e) => { if (e.target === dialog) dialog.close(); });
      dialog.addEventListener('keydown', (e) => {
        if (e.key === 'ArrowLeft') { e.preventDefault(); openAt(curIdx - 1); }
        else if (e.key === 'ArrowRight') { e.preventDefault(); openAt(curIdx + 1); }
      });
    });
  }

  document.addEventListener('DOMContentLoaded', () => {
    initSyncRows();
    initTabs();
    initDecks();
    initColToggles();
    initAtlas();
  });
})();
