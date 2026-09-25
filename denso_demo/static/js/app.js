// DENSO Factory Memory — Operator Copilot & Split-Screen PlanA Multimodal Canvas
// 3-Layer Architecture: Layer A (Visual Doc) -> Layer B (Digital Thread) -> Layer C (Deviation Engine)

let currentGeneratedRuleId = null;
let _msgCounter = 0;

// Chat Session Persistence (Lưu & Khôi phục hội thoại khi chuyển tab)
const CHAT_STORAGE_KEY = 'denso_chat_history_v1';
let chatSession = [];

// Canvas State Management
let currentCanvasScale = 1.0;
let currentCanvasTranslate = { x: 0, y: 0 };
let currentCanvasDocCode = 'DOC-DWG-HP4';
let currentCanvasPageNum = 1;
let currentCanvasBoxes = [];
let isStudioApproved = false;

// ==============================================================================
// CHAT SESSION PERSISTENCE (Lưu & Khôi phục lịch sử chat qua LocalStorage)
// ==============================================================================
function saveChatSession() {
  try {
    if (chatSession.length > 50) {
      chatSession = chatSession.slice(chatSession.length - 50);
    }
    localStorage.setItem(CHAT_STORAGE_KEY, JSON.stringify(chatSession));
    updateChatCountBadge();
  } catch (e) {
    console.warn('Không thể lưu phiên chat vào localStorage:', e);
  }
}

function updateChatCountBadge() {
  const badge = document.getElementById('chat-session-count');
  if (!badge) return;
  const userMsgCount = chatSession.filter(m => m.role === 'user').length;
  if (userMsgCount > 0) {
    badge.innerText = `(${userMsgCount} câu hỏi đã lưu)`;
    badge.style.display = 'inline';
  } else {
    badge.innerText = '';
  }
}

function clearChatSession() {
  const chatHistory = document.getElementById('chat-history');
  if (chatSession.length === 0 && (!chatHistory || chatHistory.children.length <= 1)) {
    return;
  }
  if (!confirm('Bạn có chắc muốn làm mới và xóa toàn bộ lịch sử hội thoại hiện tại không?')) return;

  localStorage.removeItem(CHAT_STORAGE_KEY);
  chatSession = [];

  if (chatHistory) {
    chatHistory.innerHTML = `
      <div class="message-row assistant">
        <div class="message-avatar">D</div>
        <div class="message-bubble">
          <strong>Chào mừng Kỹ sư / Giám khảo DENSO!</strong><br>
          Tôi là <strong>LINE-SENSEI Copilot</strong> tích hợp trực tiếp <strong>PlanA Multimodal Canvas</strong>.<br><br>
          Khác biệt vượt trội:<br>
          • 📐 <strong>Khi hỏi thông số kỹ thuật:</strong> Màn hình bên phải tự động mở Bản vẽ CAD/SOP và <em>zoom/pan chuẩn xác đến BBox màu đỏ</em>.<br>
          • 🧠 <strong>Khi phát hiện Điểm Mù (Knowledge Gap):</strong> Màn hình bên phải chuyển sang <em>Phòng Phỏng Vấn Socratic & vẽ thêm Node mới vào Neo4j Graph ngay trước mắt bạn</em>!<br><br>
          <em>Bấm vào các kịch bản demo bên trái để bắt đầu trải nghiệm!</em>
        </div>
      </div>
    `;
  }

  resetCanvasToEmpty();
  updateChatCountBadge();
}

function resetCanvasToEmpty() {
  switchCanvasMode('bbox');
  const badge = document.getElementById('canvas-doc-badge');
  const overlay = document.getElementById('canvas-svg-overlay');
  const floatingTag = document.getElementById('canvas-floating-tag');
  const emptyState = document.getElementById('canvas-empty-state');
  const imgWrapper = document.getElementById('canvas-img-wrapper');
  const textWrapper = document.getElementById('canvas-text-wrapper');
  const bboxDrawer = document.getElementById('canvas-bbox-drawer');

  if (badge) badge.innerText = 'Chờ câu hỏi tra cứu';
  if (overlay) overlay.innerHTML = '';
  if (floatingTag) floatingTag.style.display = 'none';
  if (bboxDrawer) bboxDrawer.style.display = 'none';
  if (imgWrapper) imgWrapper.style.display = 'none';
  if (textWrapper) textWrapper.style.display = 'none';
  if (emptyState) emptyState.style.display = 'flex';
}

function restoreChatSession() {
  const chatHistory = document.getElementById('chat-history');
  if (!chatHistory) return;

  const raw = localStorage.getItem(CHAT_STORAGE_KEY);
  if (!raw) {
    updateChatCountBadge();
    return;
  }

  try {
    const list = JSON.parse(raw);
    if (!Array.isArray(list) || list.length === 0) {
      updateChatCountBadge();
      return;
    }

    chatSession = list;
    let lastAssistant = null;

    list.forEach(item => {
      if (item.role === 'user') {
        const userRow = document.createElement('div');
        userRow.className = 'message-row user';
        userRow.innerHTML = `<div class="message-avatar">E</div><div class="message-bubble">${escapeHtml(item.text)}</div>`;
        chatHistory.appendChild(userRow);
      } else if (item.role === 'assistant' && item.data) {
        lastAssistant = item;
        const botRow = document.createElement('div');
        botRow.className = 'message-row assistant';
        const msgId = ++_msgCounter;
        const data = item.data;
        const rtype = data.response_type || (data.has_gap ? 'KNOWLEDGE_GAP' : 'ANSWER_WITH_CITATION');
        let html = '';

        if (rtype === 'CAUTION_MISMATCH_ALERT') {
          html = renderMismatchAlert(data, msgId);
        } else if (rtype === 'CLARIFY_QUESTION') {
          html = renderClarifyQuestion(data, msgId);
        } else if (rtype === 'KNOWLEDGE_GAP') {
          html = renderKnowledgeGap(data, item.userQuery || '', msgId);
        } else {
          html = renderAnswerWithCitation(data, msgId);
        }

        botRow.innerHTML = `<div class="message-avatar">D</div>${html}`;
        chatHistory.appendChild(botRow);
      } else if (item.role === 'knowledge_approved' && item.data) {
        const confirmRow = document.createElement('div');
        confirmRow.className = 'message-row assistant';
        confirmRow.innerHTML = `
          <div class="message-avatar" style="background:#10b981;">✓</div>
          <div class="message-bubble" style="border:1px solid #10b981;background:rgba(16,185,129,0.08);">
            <strong style="color:#34d399;">🎉 THÀNH CÔNG: TRI THỨC MỚI ĐÃ ĐƯỢC CHẮT LỌC VÀ LƯU VÀO ĐỒ THỊ!</strong><br>
            Node mới: <strong>${escapeHtml(item.data.knowledge_code)}: ${escapeHtml(item.data.title)}</strong> đã liên kết thành công với <em>${escapeHtml(item.data.expert_name)}</em> và <em>${escapeHtml(item.data.machine_name)}</em> trên Neo4j Graph Database!<br>
            <span style="font-size:11px;color:var(--text-dim);font-family:var(--font-mono);">Bolt Protocol: bolt://localhost:7687 • Qdrant Vector Collection: denso_knowledge</span>
          </div>`;
        chatHistory.appendChild(confirmRow);
      }
    });

    chatHistory.scrollTop = chatHistory.scrollHeight;
    updateChatCountBadge();

    // Khôi phục trạng thái visual canvas của câu trả lời gần nhất nếu không có tham số URL kích hoạt demo
    const urlParams = new URLSearchParams(window.location.search);
    if (!urlParams.get('step') && lastAssistant && lastAssistant.data) {
      const data = lastAssistant.data;
      const rtype = data.response_type || (data.has_gap ? 'KNOWLEDGE_GAP' : 'ANSWER_WITH_CITATION');
      if (rtype === 'KNOWLEDGE_GAP') {
        switchToSocraticStudio(data, lastAssistant.userQuery || '');
      } else if (data.visual_target) {
        loadSplitCanvasDocument(
          data.visual_target.doc_code,
          data.visual_target.page_number || 1,
          data.visual_target.bbox,
          data.visual_target.label
        );
      } else if (data.citations && data.citations.length > 0) {
        const c = data.citations[0];
        if (c.doc_code && c.bbox && c.bbox.length === 4) {
          loadSplitCanvasDocument(c.doc_code, c.page_number || 1, c.bbox, c.title || 'Trích dẫn');
        }
      }
    }
  } catch (e) {
    console.error('Lỗi khi khôi phục chatSession từ localStorage:', e);
  }
}

// ==============================================================================
// DEMO QUERY SHORTCUTS (Sidebar Quick Cards)
// ==============================================================================
function setDemoQuery(step) {
  const input = document.getElementById('chat-input');
  if (!input) return;
  if (step === 'hero') {
    input.value = 'Torque bu lông M6 Jig stator HP4';
  } else if (step === 'thread') {
    input.value = 'Mã lỗi E-102 trạm Station 2';
  } else if (step === 'clarify') {
    input.value = 'kiểm tra độ dơ';
  } else if (step === 1) {
    input.value = 'Quy chuẩn độ rung máy M12 là bao nhiêu?';
  } else if (step === 2) {
    input.value = 'Máy M12 bị rung giật khi nhiệt độ xưởng lên 45°C';
  } else if (step === 3) {
    input.value = 'Nhiệt độ 45°C máy M12 rung thì xử lý thế nào?';
  }
  input.focus();
  setTimeout(() => { sendMessage(); }, 300);
}

// ==============================================================================
// CORE: sendMessage — Fetches /api/chat/ and auto-triggers Split-Screen Canvas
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

  // Lưu tin nhắn người dùng vào phiên chat
  chatSession.push({
    role: 'user',
    text: text,
    timestamp: new Date().toISOString()
  });
  saveChatSession();

  // 2. Loading indicator
  if (btnSend) btnSend.disabled = true;
  const loadingRow = document.createElement('div');
  loadingRow.className = 'message-row assistant';
  loadingRow.id = 'loading-bubble';
  loadingRow.innerHTML = `
    <div class="message-avatar">D</div>
    <div class="message-bubble" style="color:var(--text-muted);">
      <em>Đang phân tích qua 3 tầng: Layer A (PlanA Eye) &rarr; Layer B (Digital Thread) &rarr; Layer C (Deviation Engine)...</em>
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
    catch (e) { throw new Error(`Máy chủ trả về phản hồi không hợp lệ (${response.status}): ${rawText.slice(0, 80)}`); }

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
      // AUTO-TRIGGER RIGHT CANVAS: Dùng visual_target thực tế trả về từ Backend
      if (data.visual_target) {
        loadSplitCanvasDocument(
          data.visual_target.doc_code,
          data.visual_target.page_number || 1,
          data.visual_target.bbox,
          data.visual_target.label
        );
      }
    } else if (rtype === 'CLARIFY_QUESTION') {
      html = renderClarifyQuestion(data, msgId);
    } else if (rtype === 'KNOWLEDGE_GAP') {
      html = renderKnowledgeGap(data, text, msgId);
      // AUTO-TRIGGER RIGHT CANVAS: Switch to Socratic Interview & Neo4j Live Graph Studio
      switchToSocraticStudio(data, text);
    } else {
      html = renderAnswerWithCitation(data, msgId);
      // Auto-trigger right canvas with visual_target or primary citation from Backend
      if (data.visual_target) {
        loadSplitCanvasDocument(
          data.visual_target.doc_code,
          data.visual_target.page_number || 1,
          data.visual_target.bbox,
          data.visual_target.label
        );
      } else if (data.citations && data.citations.length > 0) {
        const c = data.citations[0];
        if (c.doc_code && c.bbox && c.bbox.length === 4) {
          loadSplitCanvasDocument(c.doc_code, c.page_number || 1, c.bbox, c.title || 'Trích dẫn');
        }
      }
    }

    botRow.innerHTML = `<div class="message-avatar">D</div>${html}`;
    chatHistory.appendChild(botRow);
    chatHistory.scrollTop = chatHistory.scrollHeight;

    // Lưu phản hồi bot vào phiên chat
    chatSession.push({
      role: 'assistant',
      data: data,
      userQuery: text,
      timestamp: new Date().toISOString()
    });
    saveChatSession();

  } catch (err) {
    console.error(err);
    const loadingElem = document.getElementById('loading-bubble');
    if (loadingElem) loadingElem.remove();
    const errRow = document.createElement('div');
    errRow.className = 'message-row assistant';
    errRow.innerHTML = `<div class="message-avatar">D</div><div class="message-bubble" style="color:#f87171;">Có lỗi xảy ra: ${escapeHtml(err.message)}</div>`;
    chatHistory.appendChild(errRow);
  } finally {
    if (btnSend) btnSend.disabled = false;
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
    <div class="diff-grid" style="margin-top:10px;">
      <div class="diff-box source">
        <div class="diff-label">Bản Vẽ Thiết Kế (${escapeHtml(dev.source_doc_code || 'REV.C')})</div>
        <div class="diff-val" style="color:#34d399;">${escapeHtml(dev.source_val)}</div>
      </div>
      <div class="diff-box target">
        <div class="diff-label">SOP Trạm Cũ (${escapeHtml(dev.target_doc_code || 'REV.B')})</div>
        <div class="diff-val" style="color:#f87171;">${escapeHtml(dev.target_val)}</div>
      </div>
    </div>` : '';

  const actionHtml = dev.recommended_action ? `
    <div class="action-recommendation-box" style="margin-top:10px;">
      <div class="action-title">HÀNH ĐỘNG KHUYẾN NGHỊ (RECOMMENDED ACTION):</div>
      <div class="action-text">${escapeHtml(dev.recommended_action)}</div>
    </div>` : '';

  return `
    <div class="message-bubble" style="padding:0;background:transparent;border:none;">
      <div class="mismatch-card">
        <div class="mismatch-header">
          <div class="mismatch-title">⚠️ CẢNH BÁO LỆCH CHUẨN TÀI LIỆU (SPEC DRIFT DETECTED)</div>
          <span class="${severityClass}">${severity}</span>
        </div>
        ${renderAgentThoughtSteps(data.thought_steps || [])}
        <div style="font-size:13px;line-height:1.65;margin-bottom:12px;">
          ${parseMarkdown(data.answer || '')}
        </div>
        ${diffHtml}
        <div style="margin:10px 0 4px;font-size:11px;font-weight:600;">
          ĐỘ NGUY CƠ SAI HỎNG: <span style="color:#f87171;font-size:14px;font-weight:800;margin-left:4px;">${riskPct}%</span>
        </div>
        <div style="height:6px;background:rgba(255,255,255,0.08);border-radius:3px;overflow:hidden;">
          <div style="height:100%;width:${riskPct}%;background:linear-gradient(90deg,#f59e0b,#ef4444);border-radius:3px;"></div>
        </div>

        <!-- Interactive Buttons Linking Directly to Right Canvas Pan/Zoom -->
        <div style="margin:14px 0 6px;display:flex;gap:8px;flex-wrap:wrap;">
          <button onclick="loadSplitCanvasDocument('DOC-DWG-HP4', 1, [210, 145, 380, 520], '🔴 BẢN VẼ REV.C: 12.5 Nm')" style="background:rgba(37,99,235,0.25);border:1px solid #3b82f6;color:#60a5fa;font-size:11px;font-weight:700;padding:7px 14px;border-radius:6px;cursor:pointer;display:flex;align-items:center;gap:6px;box-shadow:0 0 10px rgba(59,130,246,0.2);">
            👁️ Soi BBox Bản Vẽ Nguồn [REV.C: 12.5 Nm]
          </button>
          <button onclick="loadSplitCanvasDocument('DOC-SOP-HP4', 1, [450, 100, 620, 480], '⚠️ SOP TRẠM 3 REV.B: 10.0 Nm')" style="background:rgba(239,68,68,0.25);border:1px solid #ef4444;color:#f87171;font-size:11px;font-weight:700;padding:7px 14px;border-radius:6px;cursor:pointer;display:flex;align-items:center;gap:6px;">
            📄 Soi BBox SOP Trạm [REV.B: 10.0 Nm]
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
// RENDERER 2: ANSWER_WITH_CITATION (KÈM AGENT THOUGHT STEPS TỪ MCP)
// ==============================================================================
function renderAgentThoughtSteps(steps) {
  if (!steps || steps.length === 0) return '';
  const stepItems = steps.map((s, i) => `
    <div style="display:flex;align-items:flex-start;gap:8px;margin-bottom:6px;font-size:11px;">
      <span style="background:rgba(56,189,248,0.2);color:#38bdf8;padding:2px 6px;border-radius:4px;font-weight:800;font-family:monospace;white-space:nowrap;">BƯỚC ${i+1}</span>
      <div>
        <span style="font-weight:700;color:#f1f5f9;">${escapeHtml(s.action || s.tool || '')}</span>
        <div style="color:#94a3b8;font-size:11px;margin-top:2px;">${escapeHtml(s.summary || '')}</div>
      </div>
    </div>
  `).join('');

  return `
    <div class="agent-thought-container" style="background:rgba(15,23,42,0.85);border:1px solid rgba(56,189,248,0.3);border-radius:8px;padding:10px 14px;margin-bottom:12px;box-shadow:0 4px 14px rgba(0,0,0,0.3);">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;border-bottom:1px solid rgba(255,255,255,0.08);padding-bottom:6px;">
        <div style="font-size:11px;font-weight:800;color:#38bdf8;display:flex;align-items:center;gap:6px;">
          <span>⚡</span> QWEN 7B AGENTIC INVESTIGATION (MCP PROTOCOL)
        </div>
        <span style="font-size:10px;background:rgba(16,185,129,0.15);color:#34d399;border:1px solid rgba(16,185,129,0.3);padding:1px 6px;border-radius:4px;font-weight:700;">
          Đã thực thi ${steps.length} Tool
        </span>
      </div>
      <div>
        ${stepItems}
      </div>
    </div>
  `;
}

function renderAnswerWithCitation(data, msgId) {
  return `
    <div class="message-bubble">
      ${renderAgentThoughtSteps(data.thought_steps || [])}
      ${parseMarkdown(data.answer || '')}
      ${renderCitationBadges(data.citations || [])}
      ${renderDigitalThreadChain(data.digital_thread || data.digital_threads || [])}
      ${renderFeedbackBar(msgId)}
    </div>`;
}

// ==============================================================================
// RENDERER 3: CLARIFY_QUESTION
// ==============================================================================
function renderClarifyQuestion(data, msgId) {
  const options = data.clarifying_options || [];
  const optHtml = options.length > 0 ? `
    <div class="clarify-box">
      <div style="font-size:11px;font-weight:700;color:#60a5fa;margin-bottom:6px;">CHỌN NHANH NGỮ CẢNH / THIẾT BỊ:</div>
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
// ==============================================================================
function renderKnowledgeGap(data, originalText, msgId) {
  const exp = data.recommended_expert || { id: 1, name: 'Kỹ sư Nguyễn Văn Hùng', cases_count: 14, position: 'Senior Line Master' };
  const refinedText = data.refined_question || originalText;

  window.latestGapData = { expert_id: exp.id, topic: originalText, refined_question: refinedText };
  const avatarChar = (exp.name.split(' ').pop()[0] || 'H').toUpperCase();

  return `
    <div class="message-bubble" style="border-color:rgba(245,158,11,0.6);">
      ${parseMarkdown(data.answer || '')}
      <div style="margin-top:14px;background:rgba(245,158,11,0.12);border:1px solid rgba(245,158,11,0.4);border-radius:8px;padding:12px;">
        <div style="font-size:11px;font-weight:700;color:#fbbf24;margin-bottom:6px;">AI ĐÃ KÍCH HOẠT PHÒNG PHỎNG VẤN SOCRATIC BÊN PHẢI &rarr;</div>
        <div style="font-size:13px;color:#e5e7eb;line-height:1.5;font-style:italic;background:rgba(0,0,0,0.3);padding:8px 12px;border-radius:6px;">
          &ldquo;${escapeHtml(refinedText)}&rdquo;
        </div>
      </div>
      <div class="gap-alert" style="margin-top:12px;">
        <div class="gap-header"><span>CHUYÊN GIA ĐƯỢC ĐIỀU PHỐI (GRAPH ROUTING):</span></div>
        <div class="gap-body">${escapeHtml(data.gap_reason || 'Không tìm thấy quy chuẩn chính thức trong kho SOP.')}</div>
        <div class="gap-expert-card">
          <div class="expert-info">
            <div class="expert-avatar-sm" style="background:#f59e0b;">${avatarChar}</div>
            <div>
              <div class="expert-name">${escapeHtml(exp.name)}</div>
              <div class="expert-sub">${escapeHtml(exp.position || 'Senior Line Master')} &bull; <strong>${exp.cases_count || 14} ca sự cố</strong></div>
            </div>
          </div>
          <button class="btn-action" onclick="switchCanvasMode('socratic')" style="background:#f59e0b;color:#000;font-weight:700;">
            Xem Phòng Phỏng Vấn Socratic &rarr;
          </button>
        </div>
      </div>
      ${renderRelatedFilesSection(data.citations || [])}
      ${renderDigitalThreadChain(data.digital_thread || data.digital_threads || [])}
      ${renderFeedbackBar(msgId)}
    </div>`;
}

// ==============================================================================
// HELPERS: Digital Thread Chain, Citation Badges, Feedback Bar, parseMarkdown
// ==============================================================================
function renderDigitalThreadChain(threads) {
  if (!threads || threads.length === 0) return '';
  const renderedThreads = threads.map(t => {
    let steps = [];
    if (Array.isArray(t.lineage_path) && t.lineage_path.length > 0) {
      steps = t.lineage_path.slice(0, 6).map(s => `<span class="thread-step">${escapeHtml(s)}</span>`);
    } else if (t.part_id || t.machine_id) {
      const parts = [
        t.part_id ? `Part: ${t.part_id}` : '',
        t.machine_id ? `Machine: ${t.machine_id}` : '',
        t.process_step ? `Station: ${t.process_step}` : '',
        t.jig_id ? `Jig: ${t.jig_id}` : '',
        t.spec_version ? `Spec: ${t.spec_version}` : '',
        t.sop_version ? `SOP: ${t.sop_version}` : '',
        t.defect_code && t.defect_code !== 'None' ? `Lỗi: ${t.defect_code}` : '',
        t.owner_name ? `Kỹ sư: ${t.owner_name}` : ''
      ].filter(Boolean);
      steps = parts.map(s => `<span class="thread-step">${escapeHtml(s)}</span>`);
    } else if (t.node_type || t.node_id) {
      steps = [`<span class="thread-step">${escapeHtml((t.node_type || 'Node') + ': ' + (t.node_id || t.name || ''))}</span>`];
    }
    if (steps.length === 0) return '';
    const code = t.thread_code ? ` [${escapeHtml(t.thread_code)}]` : '';
    return `<div class="digital-thread-chain" style="margin-top:12px;background:rgba(139,92,246,0.12);border:1px solid rgba(139,92,246,0.35);border-radius:8px;padding:9px 12px;">
      <div style="display:flex;align-items:center;gap:6px;margin-bottom:6px;">
        <span style="font-size:11px;font-weight:800;color:#c4b5fd;letter-spacing:0.3px;">🔗 DIGITAL THREAD LINEAGE${code}:</span>
        <span style="font-size:10px;background:rgba(139,92,246,0.25);color:#ddd6fe;padding:1px 6px;border-radius:4px;font-family:var(--font-mono);">Neo4j Connected</span>
      </div>
      <div style="display:flex;align-items:center;flex-wrap:wrap;gap:6px;">
        ${steps.join('<span class="thread-arrow" style="color:#a78bfa;font-weight:700;margin:0 2px;">&rarr;</span>')}
      </div>
    </div>`;
  }).filter(Boolean);

  return renderedThreads.join('');
}

function renderRelatedFilesSection(citations) {
  if (!citations || citations.length === 0) return '';
  
  // Deduplicate citations: đảm bảo mỗi file/trang chỉ xuất hiện duy nhất 1 lần
  const uniqueCitations = [];
  const seenKeys = new Set();

  for (const c of citations) {
    const rawTitle = typeof c === 'string' ? c : (c.title || '');
    let docCode = c.doc_code || '';
    if (!docCode) {
      if (rawTitle.includes('SOP-023')) docCode = 'SOP-023';
      else if (rawTitle.includes('DOC-SOP')) docCode = 'DOC-SOP-HP4';
      else if (rawTitle.includes('DWG') || rawTitle.includes('DOC-DWG')) docCode = 'DOC-DWG-HP4';
      else {
        const m = rawTitle.match(/[A-Z0-9_\-]{4,}/);
        docCode = m ? m[0] : rawTitle;
      }
    }
    const pageNum = c.page_number || 1;
    const dedupKey = `${docCode}_p${pageNum}`.toLowerCase();

    // LỌC BỎ NGHIÊM NGẶT: Không hiển thị trích dẫn có độ tin cậy yếu (< 70%)
    const confVal = parseInt(c.confidence);
    if (!isNaN(confVal) && confVal < 70) {
      continue;
    }

    if (!seenKeys.has(dedupKey)) {
      seenKeys.add(dedupKey);
      uniqueCitations.push({ ...c, resolvedDocCode: docCode, resolvedPageNum: pageNum });
    }
  }

  // Giới hạn hiển thị tối đa 4 tài liệu liên quan nhất
  const displayCitations = uniqueCitations.slice(0, 4);

  const cards = displayCitations.map(c => {
    const rawTitle = typeof c === 'string' ? c : (c.title || '');
    const title = escapeHtml(rawTitle);
    const docTitle = escapeHtml(c.document_title || '');
    const conf = c.confidence ? escapeHtml(c.confidence) : '';
    const isCanonical = c.is_canonical === true;
    let tagColor = c.badge_color || (isCanonical ? '#34d399' : '#60a5fa');
    let tagText = c.badge_label || (isCanonical ? '✓ TÀI LIỆU CHUẨN' : (c.type || '📄 THAM KHẢO LIÊN QUAN'));
    let tagBg = isCanonical ? 'rgba(16,185,129,0.15)' : (tagColor === '#f59e0b' ? 'rgba(245,158,11,0.15)' : 'rgba(59,130,246,0.15)');
    let tagBorder = isCanonical ? 'rgba(16,185,129,0.4)' : (tagColor === '#f59e0b' ? 'rgba(245,158,11,0.4)' : 'rgba(59,130,246,0.4)');

    let cleanRaw = (c.content || '')
      .replace(/^[a-zA-Z\s;,\.]{1,20}(?=Warning|Caution|Notice|Lưu ý|Quy trình|Mã|Tiêu đề|Hiện tượng)/i, '')
      .trim();
    const snippet = cleanRaw ? escapeHtml(cleanRaw.slice(0, 150) + (cleanRaw.length > 150 ? '...' : '')) : '';
    
    const docCode = c.resolvedDocCode || c.doc_code || 'SOP-023';
    const pageNum = c.resolvedPageNum || c.page_number || 1;
    const bboxStr = (c.bbox && c.bbox.length === 4) ? JSON.stringify(c.bbox) : 'null';

    return `
      <div class="evidence-file-item" style="background:rgba(15,23,42,0.7);border:1px solid rgba(255,255,255,0.08);border-radius:8px;padding:10px 12px;margin-bottom:8px;">
        <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:8px;margin-bottom:6px;">
          <div style="font-weight:700;color:#f1f5f9;font-size:12px;display:flex;align-items:center;gap:6px;">
            <span style="color:#60a5fa;">📁</span>
            <span>${title}</span>
            ${docTitle && docTitle !== title ? `<span style="color:#94a3b8;font-weight:400;font-size:11px;">(${docTitle})</span>` : ''}
          </div>
          <div style="display:flex;gap:6px;align-items:center;">
            <span style="background:${tagBg};border:1px solid ${tagBorder};color:${tagColor};font-size:10px;font-weight:700;padding:2px 6px;border-radius:4px;white-space:nowrap;">
              ${tagText}
            </span>
            ${conf ? `<span style="color:#fbbf24;font-size:11px;font-weight:700;font-family:monospace;">${conf}</span>` : ''}
          </div>
        </div>
        ${snippet ? `<div style="color:#94a3b8;font-size:11px;line-height:1.45;margin-bottom:8px;background:rgba(0,0,0,0.3);padding:6px 8px;border-radius:4px;border-left:2px solid ${tagColor};">${snippet}</div>` : ''}
        <div style="display:flex;justify-content:flex-end;">
          <button type="button" class="btn-canvas-preview" onclick="loadSplitCanvasDocument('${escapeHtml(docCode)}', ${pageNum}, ${bboxStr}, '${title}'); event.preventDefault();" style="background:rgba(37,99,235,0.25);border:1px solid rgba(59,130,246,0.5);color:#93c5fd;font-size:11px;font-weight:700;padding:5px 12px;border-radius:6px;cursor:pointer;display:inline-flex;align-items:center;gap:6px;transition:all 0.15s ease;" title="Xem trực tiếp trên Split Canvas bên phải (không đổi URL)">
            <span>👁️ Xem file trên Canvas (Trang ${pageNum})</span> &rarr;
          </button>
        </div>
      </div>
    `;
  }).join('');

  return `
    <div class="related-files-container" style="margin-top:14px;padding-top:10px;border-top:1px solid rgba(255,255,255,0.1);">
      <div style="font-size:11px;font-weight:800;color:#94a3b8;letter-spacing:0.5px;margin-bottom:8px;display:flex;align-items:center;gap:6px;">
        <span>📚</span> TÀI LIỆU & FILE LIÊN QUAN TRÍCH XUẤT (${displayCitations.length} FILE):
      </div>
      <div class="evidence-files-list">
        ${cards}
      </div>
    </div>
  `;
}

function renderCitationBadges(citations) {
  return renderRelatedFilesSection(citations);
}

function renderFeedbackBar(msgId) {
  return `<div class="copilot-feedback-bar" id="feedback-bar-${msgId}">
    <span class="feedback-label">Phản hồi Copilot:</span>
    <button class="btn-feedback" onclick="submitFeedback(${msgId},'correct',this)">Đúng</button>
    <button class="btn-feedback" onclick="submitFeedback(${msgId},'wrong',this)">Sai</button>
    <button class="btn-feedback" onclick="submitFeedback(${msgId},'missing',this)">Thiếu</button>
  </div>`;
}

function parseMarkdown(text) {
  if (!text) return '';
  let parsed = typeof marked !== 'undefined' ? marked.parse(text) : '<p>' + escapeHtml(text).replace(/\n/g, '<br>') + '</p>';
  // Tự động chuyển đổi các trích dẫn tài liệu như [SOP-023 Trang 1] thành nút bấm mở Canvas trực tiếp (không đổi URL)
  parsed = parsed.replace(/\[([A-Z0-9\-]+)(?:\s+Trang\s+(\d+))?\]/g, (match, docCode, pageNum) => {
    const page = pageNum ? parseInt(pageNum) : 1;
    return `<a href="javascript:void(0)" onclick="loadSplitCanvasDocument('${docCode}', ${page}, null, '${docCode} (Trang ${page})'); return false;" class="inline-doc-link" style="color:#60a5fa;font-weight:700;text-decoration:underline;cursor:pointer;" title="Bấm để mở file trên Canvas bên phải (không đổi URL)">${match}</a>`;
  });
  return parsed;
}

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

function escapeHtml(text) {
  if (typeof text !== 'string') text = String(text || '');
  const map = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#039;' };
  return text.replace(/[&<>"']/g, m => map[m]);
}


// ==============================================================================
// SPLIT-SCREEN CANVAS CONTROLLER (MODE 1: BBOX, MODE 2: SOCRATIC & NEO4J)
// ==============================================================================

function switchCanvasMode(mode) {
  const panelBbox = document.getElementById('canvas-panel-bbox');
  const panelSocratic = document.getElementById('canvas-panel-socratic');
  const btnBbox = document.getElementById('btn-mode-bbox');
  const btnSocratic = document.getElementById('btn-mode-socratic');

  if (mode === 'bbox') {
    if (panelBbox) panelBbox.style.display = 'flex';
    if (panelSocratic) panelSocratic.style.display = 'none';
    if (btnBbox) btnBbox.classList.add('active');
    if (btnSocratic) btnSocratic.classList.remove('active');
  } else {
    if (panelBbox) panelBbox.style.display = 'none';
    if (panelSocratic) panelSocratic.style.display = 'flex';
    if (btnBbox) btnBbox.classList.remove('active');
    if (btnSocratic) btnSocratic.classList.add('active');
  }
}

async function loadSplitCanvasDocument(docCode, pageNum = 1, focusBbox = null, labelText = '') {
  switchCanvasMode('bbox');
  currentCanvasDocCode = docCode;
  currentCanvasPageNum = pageNum;

  const badge = document.getElementById('canvas-doc-badge');
  const img = document.getElementById('canvas-target-img');
  const infoText = document.getElementById('canvas-bbox-info-text');
  const dot = document.getElementById('canvas-bbox-status-dot');
  const overlay = document.getElementById('canvas-svg-overlay');
  const floatingTag = document.getElementById('canvas-floating-tag');
  const emptyState = document.getElementById('canvas-empty-state');
  const imgWrapper = document.getElementById('canvas-img-wrapper');
  const textWrapper = document.getElementById('canvas-text-wrapper');
  const bboxDrawer = document.getElementById('canvas-bbox-drawer');

  if (badge) badge.innerText = `${docCode} (Trang ${pageNum})`;

  if (!focusBbox) {
    if (overlay) overlay.innerHTML = '';
    if (floatingTag) floatingTag.style.display = 'none';
    if (bboxDrawer) bboxDrawer.style.display = 'none';
  }

  try {
    const res = await fetch(`/api/document-page/${encodeURIComponent(docCode)}/?page=${pageNum}`);
    const data = await res.json();
    if (data.success && data.page) {
      if (emptyState) emptyState.style.display = 'none';
      currentCanvasBoxes = data.page.boxes || [];

      // Kiểm tra xem tài liệu có ảnh trang thực tế hay là tài liệu Text/Markdown
      if (data.page.image_url) {
        if (textWrapper) textWrapper.style.display = 'none';
        if (imgWrapper) imgWrapper.style.display = 'flex';

        img.onerror = () => {
          // Fallback an toàn nếu file ảnh không tồn tại: Chuyển sang Text View, không để hiện icon ảnh vỡ
          if (imgWrapper) imgWrapper.style.display = 'none';
          renderTextView(data.page, labelText);
        };

        img.src = data.page.image_url;

        const renderView = () => {
          if (focusBbox) {
            if (bboxDrawer) bboxDrawer.style.display = 'flex';
            renderCanvasSvgBoxes([{ box: focusBbox, label: 'focus' }]);
            zoomAndPanToBbox(focusBbox, labelText);
            if (infoText) infoText.innerText = `[${focusBbox.join(', ')}] • ${labelText || 'Vùng bằng chứng trích xuất'}`;
            if (dot) {
              dot.style.color = '#ef4444';
              dot.innerText = '● BBOX FOCUS:';
            }
          } else {
            if (overlay) overlay.innerHTML = '';
            if (floatingTag) floatingTag.style.display = 'none';
            if (bboxDrawer) bboxDrawer.style.display = 'none';
            resetCanvasZoom();
          }
        };

        if (img.complete && img.naturalWidth > 0) {
          renderView();
        } else {
          img.onload = renderView;
        }
      } else {
        // Tài liệu Text/Markdown: Hiển thị giao diện đọc tài liệu chuyên nghiệp thay vì thẻ img vỡ
        if (imgWrapper) imgWrapper.style.display = 'none';
        if (overlay) overlay.innerHTML = '';
        if (floatingTag) floatingTag.style.display = 'none';
        renderTextView(data.page, labelText);
      }
    }
  } catch (e) {
    console.error("Split canvas load error:", e);
  }
}

function renderTextView(page, labelText = '') {
  const emptyState = document.getElementById('canvas-empty-state');
  const textWrapper = document.getElementById('canvas-text-wrapper');
  const textBadge = document.getElementById('canvas-text-badge');
  const textTitle = document.getElementById('canvas-text-title');
  const textBody = document.getElementById('canvas-text-body');
  const bboxDrawer = document.getElementById('canvas-bbox-drawer');
  const infoText = document.getElementById('canvas-bbox-info-text');

  if (emptyState) emptyState.style.display = 'none';
  if (textWrapper) {
    textWrapper.style.display = 'block';
    if (textBadge) textBadge.innerText = page.doc_code || 'DOC';
    if (textTitle) textTitle.innerText = page.title || 'Tài liệu kỹ thuật';
    if (textBody) {
      const raw = page.text || 'Không có văn bản trích xuất.';
      textBody.innerHTML = typeof marked !== 'undefined' ? marked.parse(raw) : escapeHtml(raw);
    }
  }
  if (bboxDrawer) {
    bboxDrawer.style.display = 'flex';
    if (infoText) infoText.innerText = `${page.doc_code} • ${labelText || page.title || 'Nội dung văn bản trích xuất'}`;
  }
}

function renderCanvasSvgBoxes(boxes) {
  const overlay = document.getElementById('canvas-svg-overlay');
  const img = document.getElementById('canvas-target-img');
  if (!overlay || !img) return;

  overlay.innerHTML = '';
  const w = img.clientWidth || img.naturalWidth || 800;
  const h = img.clientHeight || img.naturalHeight || 600;

  // Kiểm tra nếu ảnh là snippet crop nhỏ đã chứa sẵn vùng chứng cứ (như crop_doc59...)
  const isPreCroppedSnippet = (img.naturalWidth > 0 && img.naturalWidth < 300 && img.naturalHeight < 150);

  boxes.forEach((b, idx) => {
    const box = b.box;
    if (!box || box.length !== 4) return;
    const [c0, c1, c2, c3] = box;
    if (c0 === 0 && c1 === 0 && c2 === 0 && c3 === 0) return;

    if (isPreCroppedSnippet) {
      // Đối với snippet đã crop sẵn: Viền đỏ mảnh bao quanh toàn bộ khung ảnh một cách thanh lịch
      const rect = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
      rect.setAttribute('id', `split-svg-box-${idx}`);
      rect.setAttribute('x', '2');
      rect.setAttribute('y', '2');
      rect.setAttribute('width', `${Math.max(10, w - 4)}`);
      rect.setAttribute('height', `${Math.max(10, h - 4)}`);
      rect.setAttribute('fill', 'rgba(230, 0, 18, 0.02)');
      rect.setAttribute('stroke', '#e60012');
      rect.setAttribute('stroke-width', '2');
      rect.setAttribute('rx', '4');
      rect.classList.add('pulsing-bbox-rect');
      overlay.appendChild(rect);
      return;
    }

    // Định dạng trong CSDL là [ymin, xmin, ymax, xmax]:
    const ymin = Math.min(c0, c2);
    const ymax = Math.max(c0, c2);
    const xmin = Math.min(c1, c3);
    const xmax = Math.max(c1, c3);

    const x = (xmin / 1000.0) * w;
    const y = (ymin / 1000.0) * h;
    const bw = Math.max(16, ((xmax - xmin) / 1000.0) * w);
    const bh = Math.max(16, ((ymax - ymin) / 1000.0) * h);

    const rect = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
    rect.setAttribute('id', `split-svg-box-${idx}`);
    rect.setAttribute('x', x);
    rect.setAttribute('y', y);
    rect.setAttribute('width', bw);
    rect.setAttribute('height', bh);
    // Fill siêu nhẹ (0.04) để tuyệt đối KHÔNG che chữ hay bản vẽ bên dưới
    rect.setAttribute('fill', b.label === 'table' ? 'rgba(245, 158, 11, 0.04)' : 'rgba(230, 0, 18, 0.04)');
    rect.setAttribute('stroke', b.label === 'table' ? '#f59e0b' : '#e60012');
    rect.setAttribute('stroke-width', '2.5');
    rect.setAttribute('rx', '4');
    rect.classList.add('pulsing-bbox-rect');

    overlay.appendChild(rect);
  });
}

function zoomAndPanToBbox(bbox, labelText = '') {
  const wrapper = document.getElementById('canvas-img-wrapper');
  const img = document.getElementById('canvas-target-img');
  const floatingTag = document.getElementById('canvas-floating-tag');
  if (!wrapper || !img || !bbox || bbox.length !== 4) return;

  const [c0, c1, c2, c3] = bbox;
  // Định dạng trong CSDL là [ymin, xmin, ymax, xmax]:
  const ymin = Math.min(c0, c2);
  const ymax = Math.max(c0, c2);
  const xmin = Math.min(c1, c3);
  const xmax = Math.max(c1, c3);

  const centerX = (xmin + xmax) / 2.0 / 1000.0;
  const centerY = (ymin + ymax) / 2.0 / 1000.0;

  // Kiểm tra nếu ảnh là crop nhỏ (< 300px) thì không pan/zoom quá đà làm tràn khung
  const isSmallCrop = (img.naturalWidth > 0 && img.naturalWidth < 300) || (img.clientWidth > 0 && img.clientWidth < 300);
  currentCanvasScale = isSmallCrop ? 1.15 : 1.6;
  const transX = isSmallCrop ? 0 : (0.5 - centerX) * 50;
  const transY = isSmallCrop ? 0 : (0.5 - centerY) * 50;
  currentCanvasTranslate = { x: transX, y: transY };

  wrapper.style.transform = `translate(${transX}%, ${transY}%) scale(${currentCanvasScale})`;

  // HUD BADGE CỐ ĐỊNH TRÊN GÓC CANVAS VIEWPORT:
  // Được neo tại góc trên Canvas, tuyệt đối KHÔNG bay đè lên chữ hoặc hình vẽ kỹ thuật của tài liệu
  if (floatingTag) {
    let cleanText = (labelText || 'BẰNG CHỨNG TRÍCH XUẤT').trim();
    if (cleanText.length > 42) {
      cleanText = cleanText.slice(0, 40) + '...';
    }
    floatingTag.innerHTML = `<span style="color:#ef4444;font-size:12px;">🎯</span> <span>${escapeHtml(cleanText)}</span>`;
    floatingTag.title = labelText || '';
    floatingTag.style.display = 'flex';
  }
}

function resetCanvasZoom() {
  const wrapper = document.getElementById('canvas-img-wrapper');
  const floatingTag = document.getElementById('canvas-floating-tag');
  currentCanvasScale = 1.0;
  currentCanvasTranslate = { x: 0, y: 0 };
  if (wrapper) {
    wrapper.style.transform = `translate(0%, 0%) scale(1)`;
  }
  if (floatingTag) {
    floatingTag.style.display = 'none';
  }
}

function zoomCanvas(delta) {
  const wrapper = document.getElementById('canvas-img-wrapper');
  if (!wrapper) return;
  currentCanvasScale = Math.max(0.6, Math.min(3.5, currentCanvasScale + delta));
  wrapper.style.transform = `translate(${currentCanvasTranslate.x}%, ${currentCanvasTranslate.y}%) scale(${currentCanvasScale})`;
}


// ==============================================================================
// SOCRATIC STUDIO & LIVE NEO4J GRAPH NODE GENERATION
// ==============================================================================

// ==============================================================================
// SOCRATIC STUDIO & LIVE NEO4J GRAPH NODE GENERATION (REAL BACKEND CONNECTED)
// ==============================================================================

let currentInterviewId = null;
let currentExpertId = null;
let currentRuleId = null;

function switchToSocraticStudio(data, questionText) {
  switchCanvasMode('socratic');
  currentInterviewId = data.interview_id || null;
  currentExpertId = (data.recommended_expert && data.recommended_expert.id) || 1;
  currentRuleId = null;
  isStudioApproved = false;

  const qElem = document.getElementById('studio-ai-question');
  if (qElem) {
    qElem.innerText = data.refined_question || `Chào anh Hùng, hệ thống ghi nhận tình huống: "${questionText}". Theo kinh nghiệm thực tế của anh, anh thường kiểm tra và xử lý thế nào?`;
  }

  // Update expert display in studio
  const expNameElem = document.getElementById('studio-expert-name');
  const expPosElem = document.getElementById('studio-expert-position');
  if (data.recommended_expert) {
    if (expNameElem) expNameElem.innerText = data.recommended_expert.name;
    if (expPosElem) expPosElem.innerText = `${data.recommended_expert.position || 'Senior Line Master'} • ${data.recommended_expert.cases_count || 14} ca kinh nghiệm`;
  }

  // Reset approval box and hidden nodes
  const approvalBox = document.getElementById('studio-rule-approval-box');
  if (approvalBox) approvalBox.style.display = 'none';

  const edge1 = document.getElementById('graph-new-edge-1');
  const edge2 = document.getElementById('graph-new-edge-2');
  const label = document.getElementById('graph-new-label');
  const nodeGroup = document.getElementById('graph-new-node-group');
  if (edge1) edge1.style.display = 'none';
  if (edge2) edge2.style.display = 'none';
  if (label) label.style.display = 'none';
  if (nodeGroup) nodeGroup.style.display = 'none';
}

function applyExpertPitchPreset() {
  const input = document.getElementById('studio-expert-input');
  if (input) {
    input.value = "Do keo bôi trơn dãn nở tràn vào van solenoid E-102 khi nhiệt độ >40°C, cần tăng chu kỳ xả áp từ 2h lên 30p và làm sạch ty van bằng dung môi an toàn.";
  }
}

async function submitExpertStudioReply() {
  const input = document.getElementById('studio-expert-input');
  const btn = document.getElementById('btn-studio-submit-expert');
  const val = (input ? input.value : '').trim();
  if (!val) {
    alert("Vui lòng nhập phản hồi của chuyên gia hoặc bấm nút mẫu demo nhanh!");
    return;
  }

  if (btn) {
    btn.disabled = true;
    btn.innerText = "⏳ AI Đang Chắt Lọc Tri Thức...";
  }

  try {
    const res = await fetch('/api/socratic/reply-and-synthesize/', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        interview_id: currentInterviewId,
        expert_id: currentExpertId,
        message: val
      })
    });
    const data = await res.json();
    if (!data.success) {
      alert("Lỗi chắt lọc tri thức từ máy chủ: " + (data.error || 'Vui lòng thử lại'));
      return;
    }

    currentRuleId = data.rule_id;
    currentInterviewId = data.interview_id;

    // Hiển thị Quy tắc tri thức đã được AI chắt lọc
    const approvalBox = document.getElementById('studio-rule-approval-box');
    const titleElem = document.getElementById('studio-distilled-title');
    const contentElem = document.getElementById('studio-distilled-content');
    const badgeElem = document.getElementById('studio-distilled-code');

    if (titleElem) titleElem.innerText = data.title;
    if (contentElem) contentElem.innerText = data.content;
    if (badgeElem) badgeElem.innerText = `AI ĐÃ CHẮT LỌC THÀNH QUY TẮC [${data.knowledge_code} • TIN CẬY ${data.confidence}%]:`;

    if (approvalBox) {
      approvalBox.style.display = 'block';
      approvalBox.scrollIntoView({ behavior: 'smooth' });
    }
  } catch (err) {
    console.error("Socratic reply error:", err);
    alert("Lỗi kết nối máy chủ: " + err.message);
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.innerText = "Gửi AI Phân Tích";
    }
  }
}

async function approveAndSyncToNeo4j(btn) {
  if (isStudioApproved) return;
  if (!currentRuleId) {
    alert("Chưa có quy tắc tri thức nào được tổng hợp để ký duyệt!");
    return;
  }

  if (btn) {
    btn.disabled = true;
    btn.innerText = "⏳ Đang kết nối Neo4j Engine & Qdrant...";
  }

  try {
    const res = await fetch('/api/socratic/approve-sync/', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        rule_id: currentRuleId,
        interview_id: currentInterviewId
      })
    });
    const data = await res.json();
    if (!data.success) {
      alert("Lỗi khi ký duyệt và đồng bộ: " + (data.error || 'Thử lại'));
      if (btn) {
        btn.disabled = false;
        btn.innerText = "✓ Ký Duyệt & Đẩy Vào Neo4j Graph";
      }
      return;
    }

    // 1. Cập nhật các node và edge thực tế trên SVG Neo4j Graph
    const edge1 = document.getElementById('graph-new-edge-1');
    const edge2 = document.getElementById('graph-new-edge-2');
    const label = document.getElementById('graph-new-label');
    const nodeGroup = document.getElementById('graph-new-node-group');
    const nodeCodeText = document.getElementById('graph-new-node-code');
    const nodeTitleText = document.getElementById('graph-new-node-title');
    const statusText = document.getElementById('neo4j-sync-status');

    if (nodeCodeText) nodeCodeText.textContent = data.knowledge_code || 'KR-NEW';
    if (nodeTitleText) nodeTitleText.textContent = data.title ? (data.title.slice(0, 16) + '...') : 'Quy tắc mới';

    if (edge1) edge1.style.display = 'inline';
    if (edge2) edge2.style.display = 'inline';
    if (label) label.style.display = 'inline';
    if (nodeGroup) nodeGroup.style.display = 'inline';

    if (statusText) {
      const connStr = data.neo4j_connected ? "LIVE NEO4J SYNCED" : "GRAPH PERSISTED";
      statusText.innerHTML = `<span style="width:10px;height:10px;border-radius:50%;background:#fbbf24;display:inline-block;box-shadow:0 0 12px #fbbf24;"></span> <strong style="color:#fbbf24;">+1 NODE [${data.knowledge_code}] ${connStr}!</strong>`;
    }

    if (btn) {
      btn.innerText = `✓ ĐÃ DUYỆT [${data.knowledge_code}] & SYNC NEO4J`;
      btn.style.background = "#059669";
    }

    isStudioApproved = true;

    // 2. Bổ sung thông điệp xác thực vào luồng chat bên trái
    const chatHistory = document.getElementById('chat-history');
    if (chatHistory) {
      const confirmRow = document.createElement('div');
      confirmRow.className = 'message-row assistant';
      confirmRow.innerHTML = `
        <div class="message-avatar" style="background:#10b981;">✓</div>
        <div class="message-bubble" style="border:1px solid #10b981;background:rgba(16,185,129,0.08);">
          <strong style="color:#34d399;">🎉 THÀNH CÔNG: TRI THỨC MỚI ĐÃ ĐƯỢC CHẮT LỌC VÀ LƯU VÀO ĐỒ THỊ!</strong><br>
          Node mới: <strong>${escapeHtml(data.knowledge_code)}: ${escapeHtml(data.title)}</strong> đã liên kết thành công với <em>${escapeHtml(data.expert_name)}</em> và <em>${escapeHtml(data.machine_name)}</em> trên Neo4j Graph Database!<br>
          <span style="font-size:11px;color:var(--text-dim);font-family:var(--font-mono);">Bolt Protocol: bolt://localhost:7687 • Qdrant Vector Collection: denso_knowledge</span>
        </div>`;
      chatHistory.appendChild(confirmRow);
      chatHistory.scrollTop = chatHistory.scrollHeight;

      // Lưu tin xác nhận ký duyệt vào phiên chat
      chatSession.push({
        role: 'knowledge_approved',
        data: data,
        timestamp: new Date().toISOString()
      });
      saveChatSession();
    }
  } catch (err) {
    console.error("Approve sync error:", err);
    alert("Lỗi kết nối máy chủ: " + err.message);
    if (btn) {
      btn.disabled = false;
      btn.innerText = "✓ Ký Duyệt & Đẩy Vào Neo4j Graph";
    }
  }
}

// ==============================================================================
// DRAGGABLE SPLIT PANE & EXPAND CONTROLLER (Kéo ra kéo vào / Phóng to canvas)
// ==============================================================================
let savedChatColumnWidth = null;

function initSplitLayoutResizer() {
  const handle = document.getElementById('split-drag-handle');
  const splitLayout = document.querySelector('.chat-split-layout');
  const chatCol = document.querySelector('.chat-column');

  if (!handle || !splitLayout || !chatCol) return;

  // Restore saved width from localStorage
  const savedWidth = localStorage.getItem('denso_chat_pane_width');
  if (savedWidth) {
    const parsed = parseFloat(savedWidth);
    if (!isNaN(parsed) && parsed >= 18 && parsed <= 82) {
      chatCol.style.flex = `0 0 ${parsed}%`;
      savedChatColumnWidth = parsed;
    }
  }

  let isDragging = false;

  const onStart = (e) => {
    // If chat is collapsed, restore it on drag
    if (chatCol.classList.contains('is-collapsed')) {
      chatCol.classList.remove('is-collapsed');
      const expandBtn = document.getElementById('btn-toggle-expand');
      if (expandBtn) expandBtn.innerHTML = '⛶ Mở rộng';
    }

    isDragging = true;
    document.body.classList.add('resizing-split');
    handle.classList.add('dragging');
    chatCol.classList.add('is-dragging');

    window.addEventListener('mousemove', onMove);
    window.addEventListener('touchmove', onMove, { passive: false });
    window.addEventListener('mouseup', onEnd);
    window.addEventListener('touchend', onEnd);

    if (e.type === 'mousedown') {
      e.preventDefault();
    }
  };

  const onMove = (e) => {
    if (!isDragging) return;
    if (e.cancelable && e.type === 'touchmove') e.preventDefault();

    const rect = splitLayout.getBoundingClientRect();
    const clientX = e.touches && e.touches.length > 0 ? e.touches[0].clientX : e.clientX;
    const offsetLeft = clientX - rect.left;

    // Boundaries: min 260px for chat, min 280px for canvas
    const minChatPx = 260;
    const maxChatPx = rect.width - 280;

    let clampedPx = Math.max(minChatPx, Math.min(offsetLeft, maxChatPx));
    let percentage = (clampedPx / rect.width) * 100;
    percentage = Math.max(18, Math.min(percentage, 82));

    chatCol.style.flex = `0 0 ${percentage.toFixed(2)}%`;
    savedChatColumnWidth = percentage;
  };

  const onEnd = () => {
    if (!isDragging) return;
    isDragging = false;
    document.body.classList.remove('resizing-split');
    handle.classList.remove('dragging');
    chatCol.classList.remove('is-dragging');

    if (savedChatColumnWidth) {
      localStorage.setItem('denso_chat_pane_width', savedChatColumnWidth.toFixed(2));
    }

    window.removeEventListener('mousemove', onMove);
    window.removeEventListener('touchmove', onMove);
    window.removeEventListener('mouseup', onEnd);
    window.removeEventListener('touchend', onEnd);

    // Trigger window resize so charts/svg auto-fit
    window.dispatchEvent(new Event('resize'));
  };

  handle.addEventListener('mousedown', onStart);
  handle.addEventListener('touchstart', onStart, { passive: false });

  // Double click handle to reset to 48/52 split
  handle.addEventListener('dblclick', () => {
    chatCol.classList.remove('is-collapsed');
    chatCol.style.flex = '0 0 48%';
    savedChatColumnWidth = 48;
    localStorage.setItem('denso_chat_pane_width', '48');
    const expandBtn = document.getElementById('btn-toggle-expand');
    if (expandBtn) expandBtn.innerHTML = '⛶ Mở rộng';
    window.dispatchEvent(new Event('resize'));
  });
}

function toggleCanvasExpand() {
  const chatCol = document.querySelector('.chat-column');
  const expandBtn = document.getElementById('btn-toggle-expand');
  if (!chatCol) return;

  const isCollapsed = chatCol.classList.contains('is-collapsed');
  if (isCollapsed) {
    // Restore
    chatCol.classList.remove('is-collapsed');
    const targetWidth = savedChatColumnWidth || 48;
    chatCol.style.flex = `0 0 ${targetWidth}%`;
    if (expandBtn) {
      expandBtn.innerHTML = '⛶ Mở rộng';
      expandBtn.title = 'Mở rộng Canvas toàn màn hình';
    }
  } else {
    // Expand Canvas (Collapse Chat)
    chatCol.classList.add('is-collapsed');
    if (expandBtn) {
      expandBtn.innerHTML = '◧ Khôi phục';
      expandBtn.title = 'Khôi phục lại khung chat';
    }
  }

  setTimeout(() => {
    window.dispatchEvent(new Event('resize'));
  }, 220);
}

// Initial setup on page load
document.addEventListener('DOMContentLoaded', () => {
  // Khởi tạo tính năng kéo thả chia cột (Split resizer)
  initSplitLayoutResizer();

  // Khôi phục lịch sử chat đã lưu khi chuyển tab hoặc tải lại trang
  restoreChatSession();

  // Trạng thái khởi tạo: Nếu chưa có tài liệu nào hiển thị thì đặt text chờ
  const badge = document.getElementById('canvas-doc-badge');
  if (badge && (!chatSession || chatSession.length === 0)) {
    badge.innerText = 'Chờ câu hỏi tra cứu';
  }

  // Tự động kích hoạt Socratic Demo nếu có param ?step=2 hoặc ?expert=...
  const urlParams = new URLSearchParams(window.location.search);
  const stepParam = urlParams.get('step');
  const expertParam = urlParams.get('expert');
  if (expertParam) {
    const expNameEl = document.getElementById('studio-expert-name');
    if (expNameEl) expNameEl.innerText = expertParam;
  }
  if (stepParam) {
    setTimeout(() => {
      setDemoQuery(stepParam === '2' ? 2 : stepParam);
    }, 400);
  }
});

// Điều hướng phỏng vấn Socratic thẳng vào màn hình Copilot Chat (/chat/)
function startInterviewWithExpert(expertId, expertName) {
  window.location.href = `/chat/?step=2&expert=${encodeURIComponent(expertName || '')}`;
}

