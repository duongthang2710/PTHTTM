const form = document.querySelector('#case-form'),
    $ = s => document.querySelector(s);
let latest = {};
$('#download-report').onclick = () => {
    if (!latest.report) return;
    const url = URL.createObjectURL(new Blob([JSON.stringify(latest.report, null, 2)], {type: 'application/json'}));
    const link = document.createElement('a');
    link.href = url;
    link.download = `${latest.request_id}.json`;
    link.click();
    URL.revokeObjectURL(url);
};
function resetResults() {
    latest = {};
    knowledgeMap.reset();
    $('#download-report').disabled = true;
    $('#empty').hidden = false;
    $('#timeline-box').hidden = true;
    for (const id of ['answer','warnings','timeline','cost','error','kg','node-info','thresholds',
        'sources','raw','request-id','report-status','rule-flags','dl-metadata','cypher-queries','report-json']) {
        $('#' + id).replaceChildren();
    }
    $('#prediction').textContent = 'Chưa có dự đoán cho yêu cầu này.';
    $('#whatif').textContent = 'Chỉ hiển thị khi hồ sơ hiện tại có BMI trên 25.';
    $('#shap').replaceChildren();
    $('[data-tab="response"]').click();
}

function setBusy(busy) {
    for (const control of [...form.elements, $('#clear'), $('#example')]) control.disabled = busy;
}

function showProfile(profile) {
    // The server normalizes glucose to mg/dL. Never resubmit it as mmol/L.
    const fallback = {glucose_unit: 'mg/dL', glucose_context: 'unknown'};
    for (const field of form.querySelectorAll('.form-grid [name]')) {
        field.value = profile[field.name] ?? fallback[field.name] ?? '';
    }
}

function el(tag, text, cls) {
    const n = document.createElement(tag);
    n.textContent = text;
    if (cls) n.className = cls;
    return n;
}
for (const button of document.querySelectorAll('[data-tab]')) button.onclick = () => {
    for (const b of document.querySelectorAll('[data-tab]')) b.classList.toggle('active', b === button);
    for (const p of document.querySelectorAll('.panel')) p.hidden = p.id !== button.dataset.tab;
    if (button.dataset.tab === "graph") knowledgeMap.show();
};
$('#example').onclick = () => {
    resetResults();
    $('#status').textContent = 'Đã điền hồ sơ mẫu';
    const values = {
        gender: 'Female',
        age: 52,
        bmi: 28,
        hypertension: 1,
        heart_disease: 0,
        smoking_history: 'never',
        HbA1c_level: 6.7,
        blood_glucose_level: 150,
        glucose_unit: 'mg/dL',
        glucose_context: 'unknown'
    };
    for (const [k, v] of Object.entries(values)) form.elements[k].value = v;
    form.elements.question.value = 'Đánh giá nguy cơ và giải thích HbA1c của tôi';
};
$('#clear').onclick = async () => {
    setBusy(true);
    try {
        const res = await fetch('/api/clear', {method: 'POST'});
        if (!res.ok) throw new Error('Không xóa được hồ sơ. Vui lòng thử lại.');
        const backend = form.elements.backend.value;
        form.reset();
        form.elements.backend.value = backend;
        form.elements.question.value = '';
        resetResults();
        $('#status').textContent = 'Đã xóa hồ sơ phiên';
    } catch (e) {
        $('#error').textContent = e.message;
    } finally {
        setBusy(false);
    }
};

function render(s) {
    latest = s;
    $('#empty').hidden = true;
    $('#timeline-box').hidden = false;
    $('#status').textContent = s.status === 'error' ? 'Cần kiểm tra dữ liệu' : s.answer ? (s.status === 'degraded' ? 'Hoàn tất, có thành phần cần kiểm tra' : 'Hoàn tất') : (s.trace?.at(-1)?.agent || 'Đang tải mô hình');
    $('#request-id').textContent = s.request_id || '';
    $('#report-status').textContent = s.report ? `Trạng thái ${s.report.status} · Audit ${s.audit?.recorded ? 'đã lưu' : 'chưa lưu'}` : '';
    $('#rule-flags').replaceChildren(...(s.rule_results?.flags || []).map(flag => {
        const references = (flag.evidence || []).map(source => `[${source.id}]`).join(' ');
        return el('p', `${flag.rule_id} · ${flag.message} ${references}`, 'warning');
    }));
    $('#download-report').disabled = !s.report;
    $('#dl-metadata').textContent = JSON.stringify(s.prediction?.model_metadata || {}, null, 2);
    $('#cypher-queries').textContent = JSON.stringify((s.retrieval?.cypher_queries || []).map(query => ({...query, parameters: {...query.parameters, ...(query.parameters.embedding ? {embedding: `[${query.parameters.embedding.length} chiều]`} : {})}})), null, 2);
    $('#report-json').textContent = s.report ? JSON.stringify(s.report, null, 2) : '';
    $('#answer').textContent = s.answer || 'Các agent đang phân tích…';
    if (s.answer && s.answer_mode) {
        const method = {
            source_summary: 'Tóm tắt từ nguồn',
            llm_selection: 'Ollama chọn bằng chứng · Hệ thống gắn mã nguồn',
            llm_text: 'Giải thích do mô hình soạn',
            abstain: 'Chưa đủ bằng chứng',
            medication_refusal: 'Giới hạn tư vấn thuốc',
            extractive_fallback: 'Trích nguồn dự phòng sau kiểm duyệt'
        }[s.answer_mode];
        if (method) $('#answer').prepend(el('p', method, 'small'));
    }
    $('#timeline').replaceChildren(...(s.trace || []).map(t => el('li', `${t.agent} → ${t.action}`)));
    $('#cost').textContent = `${(s.elapsed_seconds||0).toFixed(1)} giây · ${s.usage?.calls||0} lượt LLM · ${s.usage?.cache_hits||0} cache · ${s.usage?.output_tokens||0} token sinh · ${s.backend}`;
    $('#warnings').replaceChildren(...(s.warnings || []).map(w => el('p', w, 'warning')));
    const p = s.prediction;
    if (p) {
        $('#prediction').replaceChildren(el('strong', (p.probability * 100).toFixed(2) + '%'), el('p', `${p.model} · ${p.mode} · nhãn ${p.label} · ngưỡng ${p.threshold.toFixed(3)}`));
    }
    const cs = s.explanation?.contributions || [],
        max = Math.max(...cs.map(c => Math.abs(c.shap)), .001);
    $('#shap').replaceChildren(...cs.map(c => {
        const row = el('div', '', 'bar-row'),
            track = el('div', '', 'bar-track'),
            bar = el('div', '', c.shap < 0 ? 'bar negative' : 'bar');
        bar.style.width = (Math.abs(c.shap) / max * 100) + '%';
        track.append(bar);
        row.append(el('span', c.feature), track, el('span', c.shap.toFixed(3)));
        return row;
    }));
    if (s.what_if?.before) $('#whatif').textContent = `Trước: ${(s.what_if.before.probability*100).toFixed(2)}% → Sau: ${(s.what_if.after.probability*100).toFixed(2)}%. Chênh lệch ${(s.what_if.delta*100).toFixed(2)} điểm phần trăm. Chỉ là độ nhạy mô hình, không phải tác động điều trị.`;
    const sources = $('#sources');
    sources.replaceChildren(...(s.evidence || []).map(d => {
        const box = el('article', '', 'source');
        box.append(el('strong', `[${d.id}] ${d.title}`), el('p', d.text));
        const a = el('a', d.source_url);
        if (/^https?:\/\//.test(d.source_url)) {
            a.href = d.source_url;
            a.target = '_blank';
            a.rel = 'noopener noreferrer';
        }
        box.append(a, el('p', `${d.head_name} → ${d.relation} → ${d.tail_name}`));
        return box;
    }));
    $('#raw').textContent = JSON.stringify(s, null, 2);
    knowledgeMap.update(s.subgraph);
    const table = el('table', ''),
        header = el('tr', ''),
        seen = new Set();
    ['Xét nghiệm', 'Điều kiện nguồn', 'Giá trị', 'Đối chiếu'].forEach(t => header.append(el('th', t)));
    table.append(header);
    for (const t of s.thresholds || []) {
        const p = t.threshold;
        const criterion = p.op === 'range' ? `${p.value} ≤ x ${p.max_exclusive?'<':'≤'} ${p.value_max}` : `${p.op} ${p.value}`;
        const key = `${t.test}|${t.condition}|${criterion}`;
        if (seen.has(key)) continue;
        seen.add(key);
        const row = el('tr', '');
        [t.test, `${t.condition}: ${criterion} ${p.unit}`, String(t.value), t.meets ? 'Đạt ngưỡng nguồn' : 'Không đạt ngưỡng này'].forEach(v => row.append(el('td', v)));
        table.append(row);
    }
    $('#thresholds').replaceChildren(el('h3', 'Đối chiếu xét nghiệm'), seen.size ? table : el('p', 'Chưa có xét nghiệm và bối cảnh đo phù hợp.'));
}
form.onsubmit = async event => {
    event.preventDefault();
    resetResults();
    $('#status').textContent = 'Đang khởi tạo';
    try {
        const fields = new FormData(form),
            profile = {};
        setBusy(true);
        for (const [k, v] of fields)
            if (!['question', 'backend', 'glucose_unit', 'glucose_context'].includes(k) && v !== '') profile[k] = v;
        if (profile.blood_glucose_level) {
            profile.glucose_unit = fields.get('glucose_unit');
            profile.glucose_context = fields.get('glucose_context');
        }
        const res = await fetch('/api/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                question: fields.get('question'),
                profile,
                profile_mode: 'replace',
                backend: fields.get('backend')
            })
        });
        if (!res.ok) {
            const e = await res.json();
            throw new Error(e.error);
        }
        const reader = res.body.getReader(),
            decoder = new TextDecoder();
        let buffer = '';
        for (;;) {
            const {
                value,
                done
            } = await reader.read();
            if (done) break;
            buffer += decoder.decode(value, {
                stream: true
            });
            const lines = buffer.split('\n');
            buffer = lines.pop();
            for (const line of lines) {
                if (!line.trim()) continue;
                const msg = JSON.parse(line);
                if (msg.event === 'error') throw new Error(msg.message);
                if (msg.event === 'state') render(msg.data);
                if (msg.event === 'done' && latest.intent !== 'ask' &&
                    (latest.status !== 'error' || latest.missing?.length)) {
                    showProfile(latest.profile);
                    // A submitted sentence may contain old measurements as well.
                    form.elements.question.value = '';
                    if (latest.missing?.length) {
                        $('#status').textContent = 'Chờ bổ sung hồ sơ';
                    }
                }
            }
        }
    } catch (e) {
        $('#error').textContent = e.message;
        $('#status').textContent = 'Cần kiểm tra';
    } finally {
        setBusy(false);
    }
};
fetch('/api/metrics').then(r => r.json()).then(d => {
    const table = el('table', ''),
        head = el('tr', '');
    for (const s of ['Bộ', 'Mô hình', 'PR-AUC', 'F1', 'Brier']) head.append(el('th', s));
    table.append(head);
    for (const m of d.models) {
        const row = el('tr', '');
        for (const s of [m.mode, m.name, m.test.pr_auc.toFixed(3), m.test.f1.toFixed(3), m.test.brier.toFixed(3)]) row.append(el('td', s));
        table.append(row);
    }
    $('#metrics').append(table);
}).catch(() => {});
