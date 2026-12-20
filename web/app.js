// Keep interpolation and transformed coordinates aligned with surrogate.py.
function predict(point) {
  let terms = [[0, 1]];
  model.axes.forEach((axis, d) => {
    const v = point[d];
    if (!(v >= axis[0] && v <= axis.at(-1)) || (d === 3 && v > 0 && v < axis[1]))
      throw new RangeError('Outside model domain');
    let i = 0;
    while (i < axis.length - 2 && axis[i+1] <= v) i++;
    const a = axis[i], b = axis[i+1];
    const w = d === 0 ? Math.log(v/a)/Math.log(b/a)
            : d === 1 ? (1/v-1/a)/(1/b-1/a) : (v-a)/(b-a);
    terms = terms.flatMap(([base, weight]) => {
      const j = base * axis.length + i;
      return [[j, weight*(1-w)], [j+1, weight*w]];
    });
  });
  const answer = [0,0,0,0];
  for (const [idx, weight] of terms)
    model.log_values[idx].forEach((v, j) => answer[j] += weight*v);
  return answer.map(Math.exp);
}

const $ = id => document.getElementById(id);
const controls = [
  ['Pressure', 1, 8, .1, 2, 1, 'bar'],
  ['Temperature', 1250, 1700, 5, 1450, 0, 'K'],
  ['Equivalence ratio, φ', .7, 1.2, .01, 1, 2, ''],
  ['Reduced field, E/N', 80, 200, 1, 140, 0, 'Td']
];
const sliders = controls.map(([name, min, max, step, start], i) => {
  const box = document.createElement('div');
  box.innerHTML = `
    <div class="row"><label for="setting${i}">${name}</label><output for="setting${i}" id="out${i}"></output></div>
    <input type="range" class="setting" min="${min}" max="${max}" step="${step}" value="${start}" id="setting${i}">
    <div class="row ends"><span>${min}</span><span>${max}</span></div>`;
  $('fields').appendChild(box);
  const input = box.querySelector('input');
  input.oninput = refresh;
  return input;
});
const conditions = () => sliders.map(s => Number(s.value));
const chart = $('plot');
let xToField;
function plot(point, result, off) {
  const [p, t, phi, field] = point;
  const width = chart.clientWidth, height = chart.clientHeight;
  if (!width) return;
  const left = width > 425 ? 68 : 53, right = width - 18, bottom = height - 30;
  const scale = off >= 1000 ? 1000 : 1;
  const curve = Array.from({length:121}, (_, i) => predict([p,t,phi,80+i])[0]/scale);
  const minimum = Math.min(...curve, off/scale), maximum = Math.max(...curve, off/scale);
  const span = maximum - minimum;
  const x = f => left + (f - 80)/120*(right-left);
  const y = v => 20 + (maximum-v)/span * (bottom-30);
  const fmt = v => v.toFixed(Math.max(0, 1-Math.floor(Math.log10(span/4))));
  const blue = '#2155d9';
  xToField = px => Math.round(80 + Math.min(1, Math.max(0, (px-left)/(right-left))) * 120);
  const points = curve.map((v,i) => x(80+i) + ',' + y(v)).join(' ');
  let svg = `<defs><linearGradient id="wash" x1="0" x2="0" y1="0" y2="1">
    <stop stop-color="#3578fc" stop-opacity=".17"/><stop offset="1" stop-color="#3578fc" stop-opacity=".015"/>
    </linearGradient></defs><g fill="#57677c" font-family="ui-monospace,monospace" font-size="${width > 425 ? 12 : 10}">`;
  for(let i=0; i<=4; i++) {
    const value = maximum - span*i/4;
    svg += `<path d="M${left} ${y(value)}H${right}" stroke="#e5eaf0"/>
            <text x="${left-9}" y="${y(value)+4}" text-anchor="end">${fmt(value)}</text>`;
  }
  for(let f=80; f<=200; f+=width>400 ? 20 : 40)
    svg += `<text x="${x(f)}" y="${height-7}" text-anchor="middle">${f}</text>`;
  const cx = x(field), cy = y(result[0]/scale);
  svg += `</g><polygon points="${left},${bottom} ${points} ${right},${bottom}" fill="url(#wash)"/>
    <path d="M${left} ${y(off/scale)}H${right}" stroke="#d65b1e" stroke-width="2" stroke-dasharray="6 5"/>
    <polyline points="${points}" fill="none" stroke="${blue}" stroke-width="3" stroke-linejoin="round"/>
    <path d="M${cx} ${cy}V${bottom}" stroke="${blue}" stroke-dasharray="4 3" opacity=".7"/>
    <circle cx="${cx}" cy="${cy}" r="11" fill="${blue}" fill-opacity=".12"/>
    <circle cx="${cx}" cy="${cy}" r="6" fill="${blue}" stroke="white" stroke-width="2"/>`;
  chart.innerHTML = svg;
  const units = scale === 1000 ? 'ms' : 'µs';
  $('off').textContent = 'Pulse off · ' + Number((off/scale).toPrecision(4)) + ' ' + units;
  $('delay').innerHTML = Number((result[0]/scale).toPrecision(4)) + ' <small>' + units + '</small>';
  $('delta').textContent = (100*Math.abs(result[0]/off-1)).toFixed(1) + '% ' +
    (result[0] < off ? 'shorter' : 'longer') + ' than pulse off';
  chart.setAttribute('aria-label', `Delay in ${units} versus E/N. Pulse off ${fmt(off/scale)} ${units}. Select field with slider or chart.`);
}
function refresh() {
  const values = conditions();
  values.forEach((v,i) => {
    const [,min,max,,,digits,unit] = controls[i];
    const label = (v.toFixed(digits) + ' ' + unit).trim();
    $('out'+i).value = label;
    sliders[i].style.setProperty('--pct', (100*(v-min)/(max-min))+'%');
    sliders[i].setAttribute('aria-valuetext',label);
  });
  const pred = predict(values);
  const off = predict([...values.slice(0,3), 0]);
  ['O','H','OH'].forEach((name,i) => $(name).textContent = pred[i+1].toFixed(1));
  plot(values, pred, off[0]);
}
function setField(e) {
  sliders[3].value = xToField(e.clientX - chart.getBoundingClientRect().left);
  refresh();
}
chart.onpointerdown = e => { chart.setPointerCapture(e.pointerId); setField(e); };
chart.onpointermove = e => { if (chart.hasPointerCapture(e.pointerId)) setField(e); };
$('reset').onclick = () => {
  sliders.forEach((input, i) => input.value = controls[i][4]);
  refresh();
};
$('export').onclick = () => {
  const [p, t, phi, field] = conditions();
  const lines = ['pressure_bar,temperature_K,phi,field_Td,delay_us,O_ppm,H_ppm,OH_ppm'];
  for (const f of [field, 0]) {
    const x = [p,t,phi,f];
    lines.push([...x, ...predict(x)].join(','));
  }
  const link = document.createElement('a');
  link.href = URL.createObjectURL(new Blob([lines.join('\r\n')+'\r\n'], {type:'text/csv'}));
  link.download = 'HyperShock-prediction.csv';
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
};
$('performance').textContent = `The lookup table uses ${metrics.training_cases.toLocaleString('en-US')} simulated cases. On ${metrics.holdout_cases} independent cases, the following absolute percentage errors compare the table to the same reactor solver. Median in-memory Python prediction time was ${metrics.median_us.toFixed(1)} µs on the build machine.`;
$('errors').innerHTML = '<table><thead><tr><th>Output</th><th>Median</th><th>95th pct.</th><th>Max</th></tr></thead><tbody>' +
  Object.keys(metrics.median_abs_pct).map((key,i) => '<tr><th>' + ['Delay','O','H','OH'][i] + '</th>' +
    ['median_abs_pct','p95_abs_pct','max_abs_pct'].map(k => '<td>' + metrics[k][key].toFixed(2) + '%</td>').join('') + '</tr>').join('') + '</tbody></table>';
let mounted = false;
function navigate(replay) {
  $('explore').hidden = replay;
  $('replay').hidden = !replay;
  $('exploreBtn').setAttribute('aria-pressed', String(!replay));
  $('replayBtn').setAttribute('aria-pressed', String(replay));
  if (replay && !mounted) { mountReplay($('replayRoot')); mounted = true; }
  if (!replay) refresh();
}
$('exploreBtn').onclick = () => navigate(false);
$('replayBtn').onclick = () => navigate(true);
new ResizeObserver(refresh).observe(chart);
refresh();
