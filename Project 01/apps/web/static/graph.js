/* Offline D3 view. Evidence IDs are the boundary between an answer and the corpus. */
const knowledgeMap = (() => {
    const get = id => document.getElementById('kg-' + id);
    const svg = d3.select('#kg'), info = document.getElementById('node-info');
    const types = {
        Disease:['Bệnh','#194b71'], Test:['Xét nghiệm','#0a9ac9'],
        RiskFactor:['Yếu tố nguy cơ','#8853ca'], Symptom:['Triệu chứng','#d47a23'],
        Drug:['Thuốc','#009775'], DrugClass:['Nhóm thuốc','#4f8e35'],
        Lifestyle:['Lối sống','#d45277'], SideEffect:['Tác dụng phụ','#bc4c3e'],
        Precaution:['Thận trọng','#a06b39'], Substance:['Chất','#388784'],
        Target:['Đích tác động','#717db0'], TestContext:['Bối cảnh xét nghiệm','#3469d8'],
        PhysiologicalContext:['Bối cảnh sinh lý','#726964']
    };
    const labels = {
        HAS_RISK_FACTOR:'Yếu tố nguy cơ', HAS_COMPLICATION:'Biến chứng',
        DIAGNOSED_BY:'Chẩn đoán bằng', HAS_SYMPTOM:'Triệu chứng', TREATED_BY:'Điều trị bằng',
        PREVENTED_BY:'Phòng ngừa bằng', MONITORED_BY:'Theo dõi bằng', SCREENED_BY:'Sàng lọc bằng',
        AFFECTS_RECEPTOR:'Tác động lên', HAS_POSSIBLE_CAUSE:'Nguyên nhân có thể',
        INCREASES_RISK_OF:'Tăng nguy cơ', HAS_DIETARY_CONTEXT:'Chế độ ăn', OBSERVED_AT:'Ghi nhận ở',
        IS_A:'Là một dạng', AFFECTS_TEST_RESULT:'Ảnh hưởng kết quả',
        HAS_MONITORING_THRESHOLD:'Ngưỡng theo dõi', ASSOCIATED_WITH:'Liên quan đến',
        HAS_DIETARY_GOAL:'Mục tiêu ăn uống', HAS_SIDE_EFFECT:'Tác dụng phụ',
        CONTRAINDICATED_IN:'Chống chỉ định', HAS_LABEL_RESTRICTION:'Giới hạn trên nhãn',
        HAS_PRECAUTION:'Lưu ý', HAS_ACTIVE_INGREDIENT:'Hoạt chất', BELONGS_TO:'Thuộc nhóm',
        INTERACTS_WITH:'Tương tác với', INHIBITS:'Ức chế'
    };
    const home = 'Disease:dai thao duong tuyp 2';
    const fold = s => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'')
        .replaceAll('đ','d').replace(/[^a-z0-9]+/g,' ').trim().replace(/\b(typ|type|tip) ([12])\b/g,'tuyp $2');
    const create = (tag, text, cls) => {
        const item = document.createElement(tag);
        item.textContent = text;
        if (cls) item.className = cls;
        return item;
    };
    function button(text, fn) {
        const b = create('button',text);
        b.type = 'button';
        b.onclick = fn;
        return b;
    }
    let nodes, all, loading, zoom, mode, center, visible, answerIds = new Set();
    const name = id => nodes.get(id).name;
    const key = e => JSON.stringify([e.source,e.label,e.target]);
    const other = (e,id) => e.source === id ? e.target : e.source;
    function grouped(records) {
        return Array.from(d3.group(records,key).values(), rows => ({
            source:rows[0].source, target:rows[0].target, label:rows[0].label, rows
        }));
    }
    async function show() {
        if (mode) return;
        if (!nodes) {
            info.textContent = 'Đang tải đồ thị…';
            try {
                loading ??= fetch('/api/knowledge-graph').then(r => {
                    if (!r.ok) throw new Error(r.status);
                    return r.json();
                });
                const data = await loading;
                if (document.getElementById('graph').hidden || mode) return;
                nodes = new Map(data.nodes.map(n => [n.id,{...n, terms:[n.name,...n.aliases].map(fold)}]));
                all = grouped(data.edges);
            } catch {
                loading = null;
                info.replaceChildren(create('p','Không tải được kho tri thức.'),button('Thử lại',show));
                return;
            }
        }
        if (answerIds.size) answer();
        else focus(home);
    }
    function answer() {
        const rows = all.flatMap(e => e.rows.filter(r => answerIds.has(r.id)));
        if (rows.length) draw(grouped(rows),'answer');
        else {
            info.textContent = 'Lượt này chưa có bằng chứng để vẽ. Bạn có thể tìm thực thể trong kho.';
        }
    }
    function nearby(id, edges, limit) {
        // Balance relation types before adding a second branch of any type.
        const taken = new Set(edges.map(key));
        const related = all.filter(e => (e.source === id || e.target === id) && !taken.has(key(e)));
        const rank = e => Math.min(5,e.rows.length)*10 - name(other(e,id)).length;
        const groups = Array.from(d3.group(related,e=>e.label).values(), group =>
            group.sort((a,b)=>rank(b)-rank(a)));
        const added = [], seen = new Set();
        for (let i=0; i<related.length && added.length<limit; i++) {
            for (const group of groups) {
                const e = group[i];
                if (!e || added.length === limit || seen.has(other(e,id))) continue;
                seen.add(other(e,id));
                added.push(e);
            }
        }
        return [...added, ...related.filter(e=>!added.includes(e))].slice(0,limit);
    }
    function focus(id) {
        get('options').hidden = true;
        get('query').value = '';
        draw(nearby(id,[],12),'explore',id);
    }
    function expand(n) {
        if (mode === 'all') return focus(n.id);
        const more = nearby(n.id,visible,mode === 'answer' ? 10 : 5);
        if (more.length) {
            const full = new Map(all.map(e=>[key(e),e]));
            draw([...visible.map(e=>full.get(key(e))),...more],'explore',n.id);
        }
        const rest = nearby(n.id,visible,1).length;
        const actions = create('div','','kg-actions');
        actions.append(button('Đặt làm tâm',()=>focus(n.id)));
        if (rest) actions.append(button('Thêm nhánh',()=>expand(n)));
        const aliases = n.aliases.filter(a=>a!==n.name);
        info.replaceChildren(create('strong',n.name+' · '+types[n.type][0]),
            create('p',aliases.length ? 'Tên khác trong nguồn: '+aliases.join(', ') : 'Đã hiển thị '+visible.filter(e=>[e.source,e.target].includes(n.id)).length+' quan hệ của thực thể này.'),actions);
    }
    function evidence(e,index=0) {
        svg.selectAll('.kg-edge').classed('selected',d=>d===e);
        svg.selectAll('.kg-node').classed('selected',n=>[e.source,e.target].includes(n.id));
        const row = e.rows[index], bar = create('div','','kg-item');
        bar.append(create('strong',name(e.source)+' → '+labels[e.label]+' → '+name(e.target)));
        const pager = create('span','Bằng chứng '+(index+1)+' / '+e.rows.length);
        if (e.rows.length>1) {
            for (const [sign,delta] of [['‹',-1],['›',1]]) {
                const b = button(sign,()=>evidence(e,(index+delta+e.rows.length)%e.rows.length));
                b.setAttribute('aria-label',delta>0?'Bằng chứng sau':'Bằng chứng trước');
                pager.append(b);
            }
        }
        bar.append(pager);
        const source = create('a',(row.title || 'Xem tài liệu nguồn')+' ↗');
        if (/^https?:\/\//i.test(row.url)) {
            source.href = row.url;
            source.target = '_blank';
            source.rel = 'noopener noreferrer';
        }
        info.replaceChildren(bar,create('p',row.archive ? 'Chỉ lưu để đối chiếu nguồn. Đoạn này bị loại khỏi tư vấn tự động.' : row.text),
            create('code',row.id),source);
    }
    function layout(points,links,hub,w,h) {
        if (hub) {
            const leaves = points.filter(n=>n!==hub);
            hub.x=w/2; hub.y=h/2-6;
            leaves.forEach((n,i) => {
                const angle = 2*Math.PI*i/leaves.length;
                n.x=hub.x+Math.cos(angle)*(w/2-113);
                n.y=hub.y+Math.sin(angle)*(h/2-55);
            });
            return;
        }
        const big = points.length>40;
        const network = d3.forceSimulation(points).stop()
            .force('link',d3.forceLink(links.map(e=>({...e}))).id(n=>n.id).distance(big?65:225))
            .force('charge',d3.forceManyBody().strength(big?-110:-800))
            .force('space',d3.forceCollide(big?14:76))
            .force('x',d3.forceX().strength(.05)).force('y',d3.forceY().strength(.13));
        network.tick(big?115:180);
        if (big) return;
        for (const [axis,range,pad] of [['x',w,110],['y',h,60]]) {
            const scale = d3.scaleLinear().domain(d3.extent(points,n=>n[axis])).range([pad,range-pad]);
            points.forEach(n=>n[axis]=scale(n[axis]));
        }
    }
    function caption(selection,n) {
        const words=n.name.split(' '), lines=[''];
        for (const word of words) {
            let i=lines.length-1;
            if (lines[i].length+word.length>23) {
                if (i===1) { lines[i]+='…'; break; }
                lines.push(''); i++;
            }
            lines[i]+=(lines[i]?' ':'')+word;
        }
        lines.forEach((line,i)=>selection.append('tspan').attr('x',0).attr('dy',i?17:0).text(line));
    }
    function draw(edges,next,root) {
        if (!edges.length) return;
        visible=edges; mode=next; center=root;
        get('answer').disabled=!answerIds.size;
        get('answer').setAttribute('aria-pressed',mode==='answer');
        get('explore').setAttribute('aria-pressed',mode!=='answer');
        get('all').hidden=mode==='all';
        const ids = new Set(edges.flatMap(e=>[e.source,e.target]));
        const at = new Map(Array.from(ids,id=>[id,{...nodes.get(id),degree:0}]));
        edges.forEach(e=>{ at.get(e.source).degree++; at.get(e.target).degree++; });
        const points=[...at.values()], compact=points.length<=2, big=points.length>40;
        const hub=points.find(n=>n.degree===edges.length && points.length>2 && points.length<17);
        const w=compact?770:940, h=compact?225:points.length<6?385:525;
        get('name').textContent=mode==='answer'?'Bằng chứng của lượt này':mode==='all'?'Toàn bộ kho':name(root);
        get('count').textContent=points.length+' thực thể · '+edges.length+' quan hệ · '+
            d3.sum(edges,e=>e.rows.length).toLocaleString('vi-VN')+' bằng chứng';
        const legend = get('legend');
        legend.replaceChildren();
        for (const [type,[title,color]] of Object.entries(types)) {
            if (!points.some(n=>n.type===type)) continue;
            const entry=create('span',title),dot=create('i','');
            dot.style.background=color;
            entry.prepend(dot);
            legend.append(entry);
        }
        svg.selectAll('*').remove();
        svg.attr('viewBox',[0,0,w,h].join(' '));
        svg.append('defs').append('marker').attr('id','kg-tip').attr('viewBox','0 -5 10 10')
            .attr('refX',9).attr('markerWidth',7).attr('markerHeight',7).attr('orient','auto')
            .append('path').attr('d','M0,-4L10,0L0,4Z').attr('fill','#7499a6');
        const layer=svg.append('g');
        if (compact) points.forEach((n,i)=>{n.x=i?590:180;n.y=98;});
        else layout(points,edges,hub,w,h);
        points.forEach(n=>n.r=big?5+Math.min(17,Math.sqrt(n.degree)*2):n===hub?22:compact?20:14);
        const links = layer.selectAll('g.kg-edge').data(edges).join('g').attr('class','kg-edge');
        const description=e=>name(e.source)+' → '+labels[e.label]+' → '+name(e.target)+' ('+e.rows.length+')';
        links.append('title').text(description);
        const path=links.append('path').attr('class','link').attr('marker-end','url(#kg-tip)');
        const touch=links.append('path').attr('stroke','transparent').attr('stroke-width',16).attr('fill','none');
        const tag=links.append('text').text(e=>labels[e.label]+(e.rows.length>1?'  ×'+e.rows.length:''));
        const dots=layer.selectAll('g.kg-node').data(points).join('g').attr('class','kg-node')
            .classed('root',n=>n===hub).attr('aria-label',n=>n.name);
        dots.append('title').text(n=>n.name+' · '+types[n.type][0]);
        function keyboard(selection,fn) {
            selection.attr('tabindex',big?-1:0).attr('role','button')
                .on('click',(event,d)=>fn(d)).on('keydown',(event,d)=>{
                    if (event.key==='Enter' || event.key===' ') {event.preventDefault(); fn(d);}
                });
        }
        keyboard(links.attr('aria-label',description),e=>evidence(e));
        keyboard(dots,expand);
        for (const delta of [6,0]) dots.append('circle').attr('class',delta?'halo':'dot')
            .attr('r',n=>n.r+delta).attr('fill',n=>types[n.type][1]);
        const names=dots.append('text').attr('y',n=>n.r+22)
            .each(function(n){caption(d3.select(this),n);});
        // Place edge captions in free space, keeping node names readable.
        const pairs=d3.group(edges,e=>[e.source,e.target].sort().join('|'));
        function position() {
            for (const group of pairs.values()) group.forEach((e,i)=>{
                const a=at.get(e.source), b=at.get(e.target);
                const dx=b.x-a.x, dy=b.y-a.y, len=Math.hypot(dx,dy)||1;
                const bend=(i-(group.length-1)/2)*78*(a.id<b.id?1:-1);
                const mx=(a.x+b.x)/2-dy*bend/len, my=(a.y+b.y)/2+dx*bend/len;
                const end = (n,pad)=>{
                    const scale=(n.r+pad)/(Math.hypot(mx-n.x,my-n.y)||1);
                    return [n.x+(mx-n.x)*scale,n.y+(my-n.y)*scale];
                };
                e.curve='M'+end(a,4)+'Q'+[mx,my]+' '+end(b,8);
                e.x=(a.x+2*mx+b.x)/4;
                e.y=(a.y+2*my+b.y)/4+(Math.abs(dy)<30?-10:4);
            });
            path.attr('d',e=>e.curve); touch.attr('d',e=>e.curve);
            if (big || hub || compact) {
                tag.attr('x',e=>e.x).attr('y',e=>e.y);
            } else {
                const boxes=[];
                names.each(function(n) {
                    const b=this.getBBox();
                    boxes.push([n.x-n.r-6,n.y-n.r-6,n.x+n.r+6,n.y+n.r+6]);
                    boxes.push([n.x+b.x-4,n.y+b.y-4,n.x+b.x+b.width+4,n.y+b.y+b.height+4]);
                });
                tag.each(function(e) {
                    const a=at.get(e.source),b=at.get(e.target);
                    const half=this.getComputedTextLength()/2+5;
                    let x=e.x,y=e.y;
                    const busy=()=>boxes.some(r=>r[0]<x+half && r[2]>x-half && r[1]<y+6 && r[3]>y-15);
                    for (const offset of [0,.15,-.15,.26,-.26]) {
                        x=e.x+(a.x-b.x)*offset;
                        y=e.y+(a.y-b.y)*offset;
                        if (!busy()) break;
                    }
                    const free=!busy();
                    if (free) boxes.push([x-half,y-15,x+half,y+6]);
                    d3.select(this).attr('x',x).attr('y',y).classed('crowded',!free);
                });
            }
            dots.attr('transform',n=>'translate('+n.x+','+n.y+')');
        }
        position();
        dots.call(d3.drag().clickDistance(4).on('drag',(event,n)=>{
            n.x=event.x; n.y=event.y; position();
        }));
        zoom=d3.zoom().scaleExtent([.04,12]).on('zoom',({transform})=>{
            layer.attr('transform',transform);
            if (big) {
                names.style('display',n=>transform.k>=1.3 || (n.degree>=30 && transform.k<1)?null:'none');
                tag.style('display',transform.k>2?null:'none');
            }
        });
        svg.call(zoom).on('dblclick.zoom',null);
        get('fit').onclick=()=>{
            const [x,X]=d3.extent(points,n=>n.x),[y,Y]=d3.extent(points,n=>n.y);
            const k=Math.min(1,w/(X-x+220),h/(Y-y+110));
            svg.call(zoom.transform,d3.zoomIdentity.translate(w/2-k*(x+X)/2,h/2-k*(y+Y)/2-6).scale(k));
        };
        get('fit').onclick();
        if (mode==='answer') evidence(edges[0]);
        else info.replaceChildren(create('strong',mode==='all'?'Chọn một thực thể để xem các nhánh liên quan.':'Chọn thực thể để mở rộng, chọn đường nối để đọc nguồn.'),
            create('p','Kéo để di chuyển, cuộn để thu phóng. Ký hiệu × cho biết số bằng chứng chung một quan hệ.'));
    }
    const input=get('query'), options=get('options');
    input.oninput=()=>{
        options.replaceChildren();
        const q=fold(input.value);
        options.hidden=!q || !nodes;
        if (options.hidden) return;
        const score=n=>Math.min(...n.terms.map(t=>t===q?0:t.startsWith(q)?1:t.includes(q)?2:3));
        const results=[...nodes.values()].filter(n=>score(n)<3)
            .sort((a,b)=>score(a)-score(b)||a.name.length-b.name.length);
        for (const n of results.slice(0,12)) {
            const item=button(n.name,()=>focus(n.id));
            item.append(create('small',types[n.type][0]));
            options.append(item);
        }
        if (!results.length) options.textContent='Không tìm thấy thực thể.';
    };
    get('search').onsubmit=event=>{event.preventDefault();options.querySelector('button')?.click();};
    input.onfocus=input.oninput;
    input.onkeydown=e=>{if (e.key==='Escape') options.hidden=true;};
    document.addEventListener('click',e=>{if (!get('search').contains(e.target)) options.hidden=true;});
    get('answer').onclick=answer;
    get('explore').onclick=()=>{if (nodes) focus(home);};
    get('all').onclick=()=>{if (all) draw(all,'all');};
    get('less').onclick=()=>{if (zoom) svg.call(zoom.scaleBy,.8);};
    get('more').onclick=()=>{if (zoom) svg.call(zoom.scaleBy,1.25);};
    return {
        show,
        update(graph) {
            answerIds=new Set((graph?.edges||[]).map(e=>e.id));
            get('answer').disabled=!answerIds.size;
            if (nodes && answerIds.size && !document.getElementById('graph').hidden && (!mode || mode==='answer' || center===home)) answer();
        },
        reset() {
            mode=center=null;
            visible=[]; zoom=null;
            svg.on('.zoom',null);
            get('fit').onclick=null;
            answerIds.clear();
            input.value='';
            options.hidden=true;
            for (const id of ['name','count','legend','options']) get(id).replaceChildren();
        }
    };
})();
