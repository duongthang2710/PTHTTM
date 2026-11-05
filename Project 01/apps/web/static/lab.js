const form = document.querySelector('#case-form'),
    $ = s => document.querySelector(s);
let latest = {};
form.addEventListener('submit', () => {
    $('#prediction').textContent = 'Chưa có dự đoán cho yêu cầu này.';
    $('#whatif').textContent = 'Chỉ hiển thị khi hồ sơ hiện tại có BMI trên 25.';
    $('#shap').replaceChildren();
}, {
    capture: true
});

function el(tag, text, cls) {
    const n = document.createElement(tag);
    n.textContent = text;
    if (cls) n.className = cls;
    return n;
}
for (const button of document.querySelectorAll('[data-tab]')) button.onclick = () => {
    for (const b of document.querySelectorAll('[data-tab]')) b.classList.toggle('active', b === button);
    for (const p of document.querySelectorAll('.panel')) p.hidden = p.id !== button.dataset.tab;
};
$('#example').onclick = () => {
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
    await fetch('/api/clear', {
        method: 'POST'
    });
    form.reset();
    $('#status').textContent = 'Đã xóa hồ sơ phiên';
};

function drawGraph(graph) {
    const svg = $('#kg');
    svg.replaceChildren();
    if (!graph?.nodes?.length) return;
    const ns = 'http://www.w3.org/2000/svg',
        nodes = graph.nodes.slice(0, 24),
        coords = new Map();
    nodes.forEach((n, i) => {
        const a = 2 * Math.PI * i / nodes.length;
        coords.set(n.id, [400 + 285 * Math.cos(a), 245 + 190 * Math.sin(a)]);
    });
    const drawn = new Set();
    for (const e of graph.edges) {
        if (!coords.has(e.source) || !coords.has(e.target)) continue;
        const key = `${e.source}|${e.label}|${e.target}`;
        if (drawn.has(key)) continue;
        drawn.add(key);
        const a = coords.get(e.source),
            b = coords.get(e.target),
            line = document.createElementNS(ns, 'line');
        ['x1', 'y1', 'x2', 'y2'].forEach((k, i) => line.setAttribute(k, [...a, ...b][i]));
        const title = document.createElementNS(ns, 'title');
        title.textContent = e.label;
        line.append(title);
        svg.append(line);
        const label = document.createElementNS(ns, 'text');
        label.setAttribute('x', (a[0] + b[0]) / 2);
        label.setAttribute('y', (a[1] + b[1]) / 2 - 6);
        label.setAttribute('text-anchor', 'middle');
        label.textContent = e.label;
        svg.append(label);
    }
    const colors = {
        Disease: '#0d706b',
        Symptom: '#2e668e',
        Test: '#9b652b',
        Drug: '#864e8e',
        Lifestyle: '#68833f',
        RiskFactor: '#aa553b'
    };
    for (const n of nodes) {
        const [x, y] = coords.get(n.id), circle = document.createElementNS(ns, 'circle');
        circle.setAttribute('cx', x);
        circle.setAttribute('cy', y);
        circle.setAttribute('r', 13);
        circle.setAttribute('fill', colors[n.type] || '#637783');
        circle.setAttribute('tabindex', '0');
        circle.setAttribute('role', 'button');
        circle.setAttribute('aria-label', n.name);
        const choose = () => $('#node-info').textContent = `${n.name} · ${n.type} · ${n.id}`;
        circle.onclick = choose;
        circle.onkeydown = e => {
            if (e.key === 'Enter') choose();
        };
        const text = document.createElementNS(ns, 'text');
        text.setAttribute('x', x);
        text.setAttribute('y', y + 27);
        text.setAttribute('text-anchor', 'middle');
        text.textContent = n.name.length > 24 ? n.name.slice(0, 23) + '…' : n.name;
        svg.append(circle, text);
    }
}

function render(s) {
    latest = s;
    $('#empty').hidden = true;
    $('#timeline-box').hidden = false;
    $('#status').textContent = s.answer ? 'Hoàn tất' : (s.trace?.at(-1)?.agent || 'Đang tải mô hình');
    $('#answer').textContent = s.answer || s.draft_preview || s.draft || 'Các agent đang phân tích…';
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
    drawGraph(s.subgraph);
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
    $('#send').disabled = true;
    $('#error').textContent = '';
    $('#status').textContent = 'Đang khởi tạo';
    try {
        const fields = new FormData(form),
            profile = {};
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
            }
        }
    } catch (e) {
        $('#error').textContent = e.message;
        $('#status').textContent = 'Cần kiểm tra';
    } finally {
        $('#send').disabled = false;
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