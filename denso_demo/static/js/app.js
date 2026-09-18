// DENSO Factory Memory — Operator Copilot & Deviation Engine (Vanilla JS)
// 3-Layer Architecture: Layer A (Visual Doc) -> Layer B (Digital Thread) -> Layer C (Deviation Engine)

let currentGeneratedRuleId = null;
let _msgCounter = 0;

// ==============================================================================
// DEMO QUERY SHORTCUTS (Sidebar Quick Cards)
// ==============================================================================
function setDemoQuery(step) {
  const input = document.getElementById('chat-input');
  if (!input) return;
  if (step === 'hero') {
    input.value = 'Torque bu long M6 Jig stator HP4';
  } else if (step === 'thread') {
    input.value = 'Ma loi E-102 tram Station 2';
  } else if (step === 'clarify') {
    input.value = 'kiem tra';
  } else if (step === 1) {
    input.value = 'Quy chuan do rung truc chinh may M12 la bao nhieu?';
  } else if (step === 2) {
    input.value = 'May M12 bi rung giat khi nhiet do xuong len 45C';
  } else if (step === 3) {
    input.value = 'Nhiet do 45C may M12 rung thi xu ly the nao?';
  }
  input.focus();
}

// ==============================================================================
// CORE: sendMessage — Fetches /api/chat/ and dispatches to typed renderer
// ==============================================================================
async function sendMessage() {
  const input = document.getElementById('chat-input');
  const chatHistory = document.getElementById('chat-history');
  const btnSend = document.getElementById('btn-send');
  if (!input || !chatHistory) return;

  const text = input.value.trim();
  if (!text) return;

  // 1. Render user bubble immediately
  const userRow = document.createElement('div');
  userRow.className = 'message-row user';
  userRow.innerHTML = `<div class="message-avatar">E</div><div class="message-bubble">${escapeHtml(text)}</div>`;
  chatHistory.appendChild(userRow);
  input.value = '';
  chatHistory.scrollTop = chatHistory.scrollHeight;

  // 2. Loading indicator
  btnSend.disabled = true;
  const loadingRow = document.createElement('div');
  loadingRow.className = 'message-row assistant';
  loadingRow.id = 'loading-bubble';
  loadingRow.innerHTML = `
    <div class="message-avatar">D</div>
    <div class="message-bubble" style="color:var(--text-muted);">
      <em>Dang phan tich qua 3 tang: Layer A (OCR) &rarr; Layer B (Digital Thread) &rarr; Layer C (Deviation Engine)...</em>
    </div>`;
  chatHistory.appendChild(loadingRow);
  chatHistory.scrollTop = chatHistory.scrollHeight;

  try {
    const response = await fetch('/api/chat/', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question: text })
    });

    const rawText = await response.text();
    let data;
    try { data = JSON.parse(rawText); }
    catch (e) { throw new Error(`May chu tra ve phan hoi khong hop le (${response.status}): ${rawText.slice(0, 80)}`); }

    const loadingElem = document.getElementById('loading-bubble');
    if (loadingElem) loadingElem.remove();

    // 3. Dispatch to appropriate renderer
    const botRow = document.createElement('div');
    botRow.className = 'message-row assistant';
    const msgId = ++_msgCounter;
    const rtype = data.response_type || (data.has_gap ? 'KNOWLEDGE_GAP' : 'ANSWER_WITH_CITATION');
    let html = '';

    if (rtype === 'CAUTION_MISMATCH_ALERT') {
      html = renderMismatchAlert(data, msgId);
    } else if (rtype === 'CLARIFY_QUESTION') {
      html = renderClarifyQuestion(data, msgId);
    } else if (rtype === 'KNOWLEDGE_GAP') {
      html = renderKnowledgeGap(data, text, msgId);
    } else {
      html = renderAnswerWithCitation(data, msgId);
    }

    botRow.innerHTML = `<div class="message-avatar">D</div>${html}`;
    chatHistory.appendChild(botRow);
    chatHistory.scrollTop = chatHistory.scrollHeight;

  } catch (err) {
    console.error(err);
    const loadingElem = document.getElementById('loading-bubble');
    if (loadingElem) loadingElem.remove();
    const errRow = document.createElement('div');
    errRow.className = 'message-row assistant';
    errRow.innerHTML = `<div class="message-avatar">D</div><div class="message-bubble" style="color:#f87171;">Co loi xay ra: ${escapeHtml(err.message)}</div>`;
    chatHistory.appendChild(errRow);
  } finally {
    btnSend.disabled = false;
  }
}

// ==============================================================================
// RENDERER 1: CAUTION_MISMATCH_ALERT
// Layer C Deviation Engine detects document drift between revisions
// ==============================================================================
function renderMismatchAlert(data, msgId) {
  const dev = data.deviation_data || {};
  const severity = (data.severity || dev.severity || 'CRITICAL').toUpperCase();
  const severityClass = severity === 'CRITICAL' ? 'severity-pill-critical' : 'severity-pill-medium';
  const riskPct = Math.round((data.risk_score || dev.risk_score || 0.85) * 100);

  const diffHtml = (dev.source_val && dev.target_val) ? `
    <div class="diff-grid">
      <div class="diff-box source">
        <div class="diff-label">Ban Ve Moi (${escapeHtml(dev.source_doc_code || 'REV.C')})</div>
        <div class="diff-val" style="color:#34d399;">${escapeHtml(dev.source_val)}</div>
      </div>
      <div class="diff-box target">
        <div class="diff-label">SOP Tram Cu (${escapeHtml(dev.target_doc_code || 'REV.B')})</div>
        <div class="diff-val" style="color:#f87171;">${escapeHtml(dev.target_val)}</div>
      </div>
    </div>` : '';

  const actionHtml = dev.recommended_action ? `
    <div class="action-recommendation-box">
      <div class="action-title">Hanh Dong De Xuat (RECOMMENDED ACTION):</div>
      <div class="action-text">${escapeHtml(dev.recommended_action)}</div>
    </div>` : '';

  return `
    <div class="message-bubble" style="padding:0;background:transparent;border:none;">
      <div class="mismatch-card">
        <div class="mismatch-header">
          <div class="mismatch-title">CANH BAO LECH CHUAN TAI LIEU (DOCUMENT DRIFT)</div>
          <span class="${severityClass}">${severity}</span>
        </div>
        <div style="font-size:13px;line-height:1.65;margin-bottom:12px;">
          ${parseMarkdown(data.answer || '')}
        </div>
        ${diffHtml}
        <div style="margin:10px 0 4px;font-size:11px;font-weight:600;">
          DIEM RUI RO: <span style="color:#f87171;font-size:14px;font-weight:800;margin-left:4px;">${riskPct}%</span>
        </div>
        <div style="height:6px;background:rgba(255,255,255,0.08);border-radius:3px;overflow:hidden;">
          <div style="height:100%;width:${riskPct}%;background:linear-gradient(90deg,#f59e0b,#ef4444);border-radius:3px;"></div>
        </div>
        <div style="margin:12px 0 6px;display:flex;gap:8px;flex-wrap:wrap;">
          <button onclick="openGlobalVisualModal('${escapeHtml(dev.source_doc_code || 'DOC-DWG-HP4')}', 1)" style="background:rgba(37,99,235,0.25);border:1px solid #3b82f6;color:#60a5fa;font-size:11px;font-weight:700;padding:6px 12px;border-radius:6px;cursor:pointer;display:flex;align-items:center;gap:6px;">
            👁️ Soi BBox Bản Vẽ Nguồn [REV.C]
          </button>
          <button onclick="openGlobalVisualModal('${escapeHtml(dev.target_doc_code || 'DOC-SOP-HP4')}', 1)" style="background:rgba(239,68,68,0.25);border:1px solid #ef4444;color:#f87171;font-size:11px;font-weight:700;padding:6px 12px;border-radius:6px;cursor:pointer;display:flex;align-items:center;gap:6px;">
            📄 Soi BBox SOP Trạm [REV.B]
          </button>
        </div>
        ${actionHtml}
        ${renderCitationBadges(data.citations || [])}
        ${renderDigitalThreadChain(data.digital_thread || [])}
        ${renderFeedbackBar(msgId)}
      </div>
    </div>`;
}

// ==============================================================================
// RENDERER 2: ANSWER_WITH_CITATION
// Standard RAG answer with Layer A citation evidence and Layer B thread lineage
// ==============================================================================
function renderAnswerWithCitation(data, msgId) {
  return `
    <div class="message-bubble">
      ${parseMarkdown(data.answer || '')}
      ${renderCitationBadges(data.citations || [])}
      ${renderDigitalThreadChain(data.digital_thread || [])}
      ${renderFeedbackBar(msgId)}
    </div>`;
}

// ==============================================================================
// RENDERER 3: CLARIFY_QUESTION
// AI proactively asks for machine/station context to avoid revision confusion
// ==============================================================================
function renderClarifyQuestion(data, msgId) {
  const options = data.clarifying_options || [];
  const optHtml = options.length > 0 ? `
    <div class="clarify-box">
      <div style="font-size:11px;font-weight:700;color:#60a5fa;margin-bottom:6px;">CHON NHANH NGU CANH / THIET BI:</div>
      <div class="clarify-options-grid">
        ${options.map(opt => `<button class="clarify-btn" onclick="fillAndSend(this)" data-query="${escapeHtml(opt)}">&rarr; ${escapeHtml(opt)}</button>`).join('')}
      </div>
    </div>` : '';

  return `
    <div class="message-bubble" style="border-color:rgba(59,130,246,0.4);">
      ${parseMarkdown(data.answer || '')}
      ${optHtml}
    </div>`;
}

// ==============================================================================
// RENDERER 4: KNOWLEDGE_GAP
// Unknown scenario — routes to Socratic Expert Interview
// ==============================================================================
function renderKnowledgeGap(data, originalText, msgId) {
  const exp = data.recommended_expert || { id: 1, name: 'Ky su DENSO', cases_count: 0, position: 'Senior Line Master' };
  const refinedText = data.refined_question || originalText;

  window.latestGapData = { expert_id: exp.id, topic: originalText, refined_question: refinedText };
  const avatarChar = (exp.name.split(' ').pop()[0] || 'D').toUpperCase();

  return `
    <div class="message-bubble" style="border-color:rgba(239,68,68,0.5);">
      ${parseMarkdown(data.answer || '')}
      <div style="margin-top:14px;background:rgba(37,99,235,0.12);border:1px solid rgba(59,130,246,0.4);border-radius:8px;padding:12px;">
        <div style="font-size:11px;font-weight:700;color:#60a5fa;margin-bottom:6px;">AI DA TINH CHINH CAU HOI PHONG VAN CHUYEN NGHIEP:</div>
        <div style="font-size:13px;color:#e5e7eb;line-height:1.5;font-style:italic;background:rgba(0,0,0,0.25);padding:8px 12px;border-radius:6px;">
          &ldquo;${escapeHtml(refinedText)}&rdquo;
        </div>
      </div>
      <div class="gap-alert" style="margin-top:12px;">
        <div class="gap-header"><span>DE XUAT CHUYEN GIA DAY CHUYEN PHU HOP NHAT</span></div>
        <div class="gap-body">${escapeHtml(data.gap_reason || 'Khong tim thay quy chuan chinh thuc trong kho SOP.')}</div>
        <div class="gap-expert-card">
          <div class="expert-info">
            <div class="expert-avatar-sm">${avatarChar}</div>
            <div>
              <div class="expert-name">${escapeHtml(exp.name)}</div>
              <div class="expert-sub">${escapeHtml(exp.position || 'Senior Line Master')} &bull; <strong>${exp.cases_count} ca su co</strong></div>
            </div>
          </div>
          <button class="btn-action" id="btn-trigger-gap-itw-${msgId}" onclick="startInterviewFromCurrentGap(this)">
            Gui cau hoi phong van den Chuyen gia &rarr;
          </button>
        </div>
      </div>
    </div>`;
}

// ==============================================================================
// HELPERS: Digital Thread Chain, Citation Badges, Feedback Bar, parseMarkdown
// ==============================================================================
function renderDigitalThreadChain(threads) {
  if (!threads || threads.length === 0) return '';
  const steps = threads.map(t => `<span class="thread-step">${escapeHtml((t.node_type || t.type || 'NODE') + ': ' + (t.node_id || t.name || ''))}</span>`);
  return `<div class="digital-thread-chain">
    <span style="font-size:10px;font-weight:700;color:#a78bfa;margin-right:6px;white-space:nowrap;">DIGITAL THREAD:</span>
    ${steps.join('<span class="thread-arrow">&rarr;</span>')}
  </div>`;
}

function renderCitationBadges(citations) {
  if (!citations || citations.length === 0) return '';
  const badges = citations.map(c => {
    const rawTitle = typeof c === 'string' ? c : (c.title || '');
    const title = escapeHtml(rawTitle);
    const type = escapeHtml(c.type || 'SOP');
    const conf = c.confidence ? ` <span style="color:#34d399;font-size:10px;">${escapeHtml(c.confidence)}</span>` : '';
    
    // Tự động nhận diện doc_code để soi Bounding Box
    let docCode = 'DOC-DWG-HP4';
    if (rawTitle.includes('DOC-DWG') || rawTitle.includes('Bản vẽ') || rawTitle.includes('CAD') || rawTitle.includes('REV.C')) {
      docCode = 'DOC-DWG-HP4';
    } else if (rawTitle.includes('DOC-SOP') || rawTitle.includes('SOP') || rawTitle.includes('Trạm') || rawTitle.includes('REV.B')) {
      docCode = 'DOC-SOP-HP4';
    } else {
      const match = rawTitle.match(/[A-Z0-9_-]{4,}/);
      if (match) docCode = match[0];
    }

    return `<span class="badge" onclick="openGlobalVisualModal('${escapeHtml(docCode)}', 1)" style="background:rgba(37,99,235,0.2);color:#60a5fa;border:1px solid rgba(59,130,246,0.35);cursor:pointer;display:inline-flex;align-items:center;gap:4px;" title="Bấm để mở Visual Canvas soi Bounding Box đỏ">
      👁️ <span>${title} (${type})</span>${conf}
    </span>`;
  }).join('');
  return `<div style="margin-top:12px;padding-top:8px;border-top:1px solid var(--border-subtle);display:flex;flex-wrap:wrap;gap:8px;">${badges}</div>`;
}

function renderFeedbackBar(msgId) {
  return `<div class="copilot-feedback-bar" id="feedback-bar-${msgId}">
    <span class="feedback-label">Phan hoi Copilot:</span>
    <button class="btn-feedback" onclick="submitFeedback(${msgId},'correct',this)">Dung</button>
    <button class="btn-feedback" onclick="submitFeedback(${msgId},'wrong',this)">Sai</button>
    <button class="btn-feedback" onclick="submitFeedback(${msgId},'missing',this)">Thieu</button>
  </div>`;
}

function parseMarkdown(text) {
  if (typeof marked !== 'undefined') return marked.parse(text);
  return '<p>' + escapeHtml(text).replace(/\n/g, '<br>') + '</p>';
}

// ==============================================================================
// CLOSED-LOOP FEEDBACK — POST to /api/feedback/
// ==============================================================================
async function submitFeedback(msgId, verdict, btn) {
  const bar = document.getElementById(`feedback-bar-${msgId}`);
  if (bar) bar.querySelectorAll('.btn-feedback').forEach(b => b.classList.remove('active-correct', 'active-wrong', 'active-missing'));
  const classMap = { correct: 'active-correct', wrong: 'active-wrong', missing: 'active-missing' };
  if (btn) btn.classList.add(classMap[verdict] || '');
  try {
    await fetch('/api/feedback/', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ verdict, msg_id: msgId }) });
  } catch (e) { console.warn('Feedback failed (non-blocking):', e.message); }
}

function fillAndSend(btn) {
  const query = btn.getAttribute('data-query') || btn.innerText.trim();
  const input = document.getElementById('chat-input');
  if (input) { input.value = query; sendMessage(); }
}

// ==============================================================================
// EXPERT INTERVIEW FLOWS
// ==============================================================================
async function startInterviewFromCurrentGap(btn) {
  if (!window.latestGapData) { alert('Khong tim thay thong tin phien phong van!'); return; }
  if (btn) { btn.disabled = true; btn.innerText = 'Dang ket noi Chuyen Gia...'; }
  try {
    const res = await fetch('/api/interviews/', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(window.latestGapData) });
    const data = await res.json();
    if (data.success && data.redirect_url) { window.location.href = data.redirect_url; }
    else { alert('Loi tao phong van: ' + (data.error || 'Vui long thu lai')); if (btn) btn.disabled = false; }
  } catch (e) { alert('Loi ket noi: ' + e.message); if (btn) btn.disabled = false; }
}

async function startInterviewFromGap(expertId, rawQuestion, refinedQuestion) {
  try {
    const res = await fetch('/api/interviews/', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ expert_id: expertId, topic: rawQuestion, refined_question: refinedQuestion }) });
    const data = await res.json();
    if (data.success && data.redirect_url) window.location.href = data.redirect_url;
  } catch (e) { alert('Loi tao phong van: ' + e.message); }
}

async function startInterviewWithExpert(expertId, expertName) {
  try {
    const res = await fetch('/api/interviews/', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ expert_id: expertId, topic: 'Kinh nghiem bao duong va chuan doan dung sai thiet bi gia cong chinh xac' }) });
    const data = await res.json();
    if (data.success && data.redirect_url) window.location.href = data.redirect_url;
  } catch (e) { alert('Loi: ' + e.message); }
}

async function submitExpertReply(interviewId, expertName) {
  const input = document.getElementById('expert-reply-text');
  const btn = document.getElementById('btn-expert-reply');
  const status = document.getElementById('ai-reply-status');
  const container = document.getElementById('interview-messages');

  const text = (input ? input.value : '').trim();
  if (!text) { alert('Vui long nhap noi dung!'); return; }

  if (container) {
    container.insertAdjacentHTML('beforeend', `
      <div style="display:flex;gap:12px;align-items:flex-start;">
        <div style="width:32px;height:32px;border-radius:6px;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:12px;flex-shrink:0;background:#2563eb;color:#fff;">EXP</div>
        <div style="flex:1;background:var(--bg-card);border:1px solid var(--border-subtle);padding:12px 16px;border-radius:8px;font-size:13px;line-height:1.6;">
          <strong>${escapeHtml(expertName)}:</strong>
          <div style="margin-top:4px;white-space:pre-wrap;">${escapeHtml(text)}</div>
        </div>
      </div>`);
  }

  input.value = '';
  if (btn) btn.disabled = true;
  if (status) status.style.display = 'flex';

  try {
    const res = await fetch(`/api/interviews/${interviewId}/reply/`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ message: text }) });
    const data = await res.json();
    if (data.success && data.ai_question) {
      if (container) {
        container.insertAdjacentHTML('beforeend', `
          <div style="display:flex;gap:12px;align-items:flex-start;">
            <div style="width:32px;height:32px;border-radius:6px;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:12px;flex-shrink:0;background:var(--accent-red);color:#fff;">AI</div>
            <div style="flex:1;background:var(--bg-card);border:1px solid var(--border-subtle);padding:12px 16px;border-radius:8px;font-size:13px;line-height:1.6;">
              <strong>Tro ly AI Interviewer:</strong>
              <div style="margin-top:4px;white-space:pre-wrap;">${escapeHtml(data.ai_question)}</div>
            </div>
          </div>`);
        container.scrollIntoView({ behavior: 'smooth', block: 'end' });
      }
    } else {
      alert('Loi: ' + (data.error || 'Khong nhan duoc cau hoi tu AI'));
    }
  } catch (err) { alert('Loi gui phan hoi: ' + err.message); }
  finally {
    if (btn) btn.disabled = false;
    if (status) status.style.display = 'none';
  }
}

async function generateRule(interviewId) {
  const btn = document.getElementById('btn-gen-rule');
  if (btn) { btn.disabled = true; btn.innerText = 'Dang trich xuat...'; }
  try {
    const res = await fetch(`/api/interviews/${interviewId}/generate-knowledge/`, { method: 'POST', headers: { 'Content-Type': 'application/json' } });
    const data = await res.json();
    if (data.success) {
      currentGeneratedRuleId = data.rule_id;
      const box = document.getElementById('rule-result-box');
      if (box) {
        box.style.display = 'block';
        document.getElementById('rule-code-display').innerText = data.knowledge_code;
        document.getElementById('rule-title-display').innerText = data.title;
        document.getElementById('rule-content-display').innerText = data.content;
        document.getElementById('rule-confidence-display').innerText = `Do tin cay: ${Math.round(data.confidence * 100)}%`;
      }
    }
  } catch (e) { alert('Loi trich xuat tri thuc: ' + e.message); }
  finally { if (btn) { btn.disabled = false; btn.innerText = 'Tao Tri thuc Moi (K-102)'; } }
}

async function approveRule() {
  if (!currentGeneratedRuleId) { alert('Vui long tao quy tac truoc khi phe duyet!'); return; }
  const btnApprove = document.getElementById('btn-approve');
  if (btnApprove) btnApprove.disabled = true;
  try {
    const res = await fetch(`/api/knowledge/${currentGeneratedRuleId}/approve/`, { method: 'POST', headers: { 'Content-Type': 'application/json' } });
    const data = await res.json();
    if (data.success) {
      const badge = document.getElementById('rule-status-badge');
      if (badge) { badge.className = 'badge badge-approved'; badge.innerText = 'APPROVED (ACTIVE)'; }
      document.getElementById('approve-action-row').style.display = 'none';
      document.getElementById('approve-success-banner').style.display = 'block';
    }
  } catch (e) { alert('Loi duyet quy tac: ' + e.message); if (btnApprove) btnApprove.disabled = false; }
}

// ==============================================================================
// UTILITY
// ==============================================================================
function escapeHtml(text) {
  if (typeof text !== 'string') text = String(text || '');
  const map = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#039;' };
  return text.replace(/[&<>"']/g, m => map[m]);
}

// ==============================================================================
// ĐỘT PHÁ 1 & 3: GLOBAL VISUAL MODAL & QUERY PARAM AUTO-SEND
// ==============================================================================
document.addEventListener('DOMContentLoaded', () => {
  // 1. Tự động nhận câu hỏi từ Visual Inspection Pipeline hoặc URL query param
  const params = new URLSearchParams(window.location.search);
  const qParam = params.get('q');
  if (qParam) {
    const chatInput = document.getElementById('chat-input');
    if (chatInput) {
      chatInput.value = qParam;
      setTimeout(() => { sendMessage(); }, 350);
    }
  }
});

let _globalModalRawUrl = '';
let _globalModalAnnUrl = '';

async function openGlobalVisualModal(docCode, pageNum = 1) {
  const modal = document.getElementById('global-visual-modal');
  const title = document.getElementById('global-modal-title');
  const img = document.getElementById('global-modal-image');
  if (!modal || !title || !img) return;

  title.innerText = `Đang tải bản vẽ [${docCode}] trang ${pageNum}...`;
  modal.style.display = 'flex';

  try {
    const res = await fetch(`/api/document-page/${encodeURIComponent(docCode)}/?page=${pageNum}`);
    const data = await res.json();
    if (data.success && data.page) {
      _globalModalRawUrl = data.page.raw_image_url;
      _globalModalAnnUrl = data.page.annotated_image_url;
      title.innerText = `Bản vẽ Kỹ thuật [${docCode}] — Tọa độ Bounding Box Đỏ (AI Grounded)`;
      toggleGlobalModalAnnotation(true);
    }
  } catch (e) {
    console.error("Visual modal error:", e);
  }
}

function toggleGlobalModalAnnotation(isAnnotated) {
  const img = document.getElementById('global-modal-image');
  const btnAnn = document.getElementById('btn-global-toggle-annotated');
  const btnRaw = document.getElementById('btn-global-toggle-raw');
  if (!img) return;

  if (isAnnotated) {
    img.src = _globalModalAnnUrl;
    if (btnAnn) { btnAnn.style.background = '#e60012'; btnAnn.style.boxShadow = '0 0 15px rgba(230,0,18,0.35)'; }
    if (btnRaw) { btnRaw.style.background = '#334155'; btnRaw.style.boxShadow = 'none'; }
  } else {
    img.src = _globalModalRawUrl;
    if (btnAnn) { btnAnn.style.background = '#334155'; btnAnn.style.boxShadow = 'none'; }
    if (btnRaw) { btnRaw.style.background = '#2563eb'; btnRaw.style.boxShadow = '0 0 15px rgba(37,99,235,0.35)'; }
  }
}

function closeGlobalVisualModal() {
  const modal = document.getElementById('global-visual-modal');
  if (modal) modal.style.display = 'none';
}
