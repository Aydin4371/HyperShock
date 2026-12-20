// All channels are synthetic. Nothing here reads hardware or drives the surrogate.
function mountReplay(root) {
  const duration = 12, rate = 20, limit = 2;
  const last = duration * rate;
  const sigmoid = x => 1 / (1 + Math.exp(-x));
  const samples = Array.from({ length: last + 1 }, (_, i) => {
    const t = i / rate;
    const dip = sigmoid((t - 7.2) * 4) - sigmoid((t - 9.8) * 4);
    const pressure = 3.15 + 0.13 * Math.sin(3 * t) + 0.05 * Math.sin(15 * t) - 1.85 * dip;
    return { t, pressure, dip };
  });

  // One illustrative pulse per pressure sample, on its own nanosecond time axis.
  function pulse({ t, dip }) {
    const v = [], a = [], dt = 0.25;
    let energy = 0;
    for (let n = 0; n <= 40 / dt; n++) {
      const ns = n * dt;
      const bell = (center, width) => Math.exp(-0.5 * ((ns - center) / width) ** 2);
      v.push((8.7 + 0.35 * Math.sin(4 * t) - 2.5 * dip) * bell(14, 4.4));
      a.push((6.4 + 0.45 * Math.cos(3 * t) - 4.2 * dip) * (bell(17, 3.3) + 0.17 * bell(25, 4)));
      // Trapezoidal integral. kV × A × ns = µJ.
      if (n) energy += (v[n - 1] * a[n - 1] + v[n] * a[n]) * dt / 2;
    }
    return { v, a, energy };
  }

  root.innerHTML = `
    <style>
      .hs-replay {
        --blue:#2155d9; --orange:#d65b1e; --muted:#57677c; --edge:#dce1e8;
        display:grid; gap:16px; color:#172331; font:14px/1.45 system-ui,sans-serif;
        container-type:inline-size;
      }
      .hs-replay * {box-sizing:border-box}
      .hs-replay .hs-box {background:white;border:1px solid var(--edge);border-radius:12px;padding:22px;min-width:0}
      .hs-replay .hs-grid {display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
      .hs-replay .hs-flex {display:flex;align-items:center;flex-wrap:wrap;gap:10px}
      .hs-replay .hs-between {justify-content:space-between}
      .hs-replay .hs-mono {font-family:ui-monospace,Consolas,monospace;font-variant-numeric:tabular-nums}
      .hs-replay .hs-note {color:var(--muted);font-size:13px}
      .hs-replay .hs-controls {margin-top:16px}
      .hs-replay button {
        appearance:none;display:inline-flex;align-items:center;justify-content:center;gap:7px;
        color:#172331;background:white;border:1px solid #cdd6e1;border-radius:7px;
        padding:0 12px;height:38px;cursor:pointer;font:600 13px system-ui,sans-serif;
      }
      .hs-replay button:hover {background:#f1f5fa}
      .hs-replay button:focus-visible,.hs-replay input:focus-visible {outline:3px solid #83a8ff;outline-offset:2px}
      .hs-replay [data-play] {color:white;background:var(--blue);border-color:var(--blue);width:95px}
      .hs-replay [data-play]:hover {background:#1845b6}
      .hs-replay [data-play]::before {content:"";border:6px solid transparent;border-left:10px solid currentColor;border-right:0}
      .hs-replay [data-play].hs-playing::before {border:0;border-inline:3px solid currentColor;width:4px;height:11px;box-sizing:content-box}
      .hs-replay input[type=range] {flex:1;min-width:90px;accent-color:var(--blue);cursor:pointer;margin:0 4px}
      .hs-replay .hs-title {font-size:17px;font-weight:650;letter-spacing:-.3px}
      .hs-replay .hs-value {font-size:21px;letter-spacing:-.7px;font-weight:600}
      .hs-replay .hs-key {color:var(--muted);font-size:13px;gap:16px;margin:12px 0}
      .hs-replay .hs-key span {display:inline-flex;gap:6px;align-items:center}
      .hs-replay .hs-key i {display:inline-block;width:17px;border-top:3px solid var(--blue)}
      .hs-replay .hs-key .hs-amp {border-color:var(--orange)}
      .hs-replay .hs-key .hs-limit {border-top:2px dashed var(--orange)}
      .hs-replay .hs-plot {display:block;width:100%;height:210px;margin:0 0 14px}
      .hs-replay [data-status] {font-weight:600;color:#146453}
      .hs-replay [data-status].hs-alert {color:#ac4110}
      @container (max-width:790px) {
        .hs-replay .hs-grid {grid-template-columns:minmax(0,1fr)}
        .hs-replay .hs-box {padding:16px}
        .hs-replay input[type=range] {order:3;flex-basis:100%;margin:5px 0}
        .hs-replay [data-clock] {margin-left:auto}
      }
      @container (max-width:460px) {
        .hs-replay .hs-title {font-size:15px}
        .hs-replay .hs-value {font-size:18px}
        .hs-replay .hs-controls {gap:7px}
        .hs-replay button {padding:0 9px}
        .hs-replay [data-play] {width:84px}
        .hs-replay [data-clock] {order:4;margin:0 auto}
        .hs-replay [data-jump] {margin-left:auto}
      }
    </style>
    <div class="hs-replay">
      <div class="hs-box">
        <div class="hs-flex hs-between">
          <div class="hs-title">Synthetic test run</div>
          <div class="hs-note">Simulated signals only · No hardware connected</div>
        </div>
        <div class="hs-flex hs-controls">
          <button type="button" data-play></button>
          <button type="button" data-reset>Reset</button>
          <input type="range" min="0" max="${last}" value="0" aria-label="Replay time">
          <span class="hs-mono" data-clock></span>
          <button type="button" data-jump>Jump to dip</button>
        </div>
      </div>
      <div class="hs-grid">
        <div class="hs-box">
          <div class="hs-flex hs-between">
            <div class="hs-title">Chamber pressure</div>
            <div class="hs-value hs-mono" data-pressure></div>
          </div>
          <div class="hs-flex hs-key">
            <span><i></i>Pressure (bar)</span>
            <span><i class="hs-limit"></i>Warning below ${limit} bar</span>
          </div>
          <svg class="hs-plot" data-trace role="img" aria-label="Pressure over 12 seconds with a dip near 8 seconds"></svg>
          <div role="status" data-status></div>
          <div class="hs-note">The pressure threshold only triggers a demo alert.</div>
        </div>
        <div class="hs-box">
          <div class="hs-flex hs-between">
            <div class="hs-title">Pulse energy</div>
            <div class="hs-value hs-mono" data-energy></div>
          </div>
          <div class="hs-flex hs-key">
            <span><i></i>Voltage (kV)</span>
            <span><i class="hs-amp"></i>Current (A)</span>
          </div>
          <svg class="hs-plot" data-pulse role="img" aria-label="Synthetic voltage and current over a single 40 nanosecond pulse"></svg>
          <strong>Electrical energy per pulse</strong>
          <div class="hs-note">Integrated voltage × current over 40 ns. Gas heating is not modeled.</div>
        </div>
      </div>
    </div>`;

  const find = selector => root.querySelector(selector);
  const play = find('[data-play]'), slider = find('input');
  const trace = find('[data-trace]'), wave = find('[data-pulse]');
  const status = find('[data-status]');
  let frame = 0, timer = null;

  // Draw at the displayed width so tick labels stay legible on narrow screens.
  function chart(svg, yMax, xStep, unit) {
    const width = Math.max(160, svg.clientWidth - 62);
    const x = f => 32 + f * width;
    const y = value => 176 - 162 * value / yMax;
    const ticks = [0, 1, 2, 3, 4];
    const axes = ticks.map(i => `
      <path d="M${x(0)} ${y(i * yMax / 4)}h${width}" stroke="#e3e8ef"/>
      <text x="24" y="${y(i * yMax / 4) + 4}" text-anchor="end">${i * yMax / 4}</text>
      <text x="${x(i / 4)}" y="200" text-anchor="middle">${i * xStep} ${unit}</text>`).join('');
    svg.innerHTML = `<g fill="#57677c" font-size="11" class="hs-mono">${axes}</g>`;
    const points = values => values.map((v, i) =>
      `${x(i / (values.length - 1)).toFixed(2)},${y(v).toFixed(2)}`);
    return { x, y, points };
  }

  let history, pressurePoints, waveform;
  function layout() {
    history = chart(trace, 4, duration / 4, 's');
    pressurePoints = history.points(samples.map(s => s.pressure));
    trace.insertAdjacentHTML('beforeend', `
      <path d="M${history.x(0)} ${history.y(limit)} H${history.x(1)}" stroke="var(--orange)" stroke-dasharray="5 4"/>
      <polyline fill="none" stroke="#aec0db" stroke-width="2" points="${pressurePoints.join(' ')}"/>
      <polyline fill="none" stroke="var(--blue)" stroke-width="2.5" data-elapsed/>
      <line stroke="#718198" y1="14" y2="176" stroke-dasharray="3 3" data-marker/>
      <circle r="5" stroke="white" stroke-width="2" data-dot/>`);
    waveform = chart(wave, 10, 10, 'ns');
    wave.insertAdjacentHTML('beforeend', `
      <polyline fill="none" stroke="var(--blue)" stroke-width="2.5" data-volts/>
      <polyline fill="none" stroke="var(--orange)" stroke-width="2.5" data-amps/>`);
    update();
  }

  function update() {
    const sample = samples[frame], low = sample.pressure < limit;
    const { v, a, energy } = pulse(sample);
    slider.value = frame;
    slider.setAttribute('aria-valuetext', `${sample.t.toFixed(2)} seconds`);
    find('[data-clock]').textContent = `${sample.t.toFixed(2)} / ${duration} s`;
    find('[data-pressure]').textContent = `${sample.pressure.toFixed(2)} bar`;
    find('[data-energy]').textContent = `${energy.toFixed(1)} µJ`;
    const message = low ? 'Simulated flameout warning' : 'Pressure above warning threshold';
    if (status.textContent !== message) {
      status.textContent = message;
      status.classList.toggle('hs-alert', low);
    }
    const x = history.x(frame / last);
    find('[data-marker]').setAttribute('x1', x);
    find('[data-marker]').setAttribute('x2', x);
    const dot = find('[data-dot]');
    dot.setAttribute('cx', x);
    dot.setAttribute('cy', history.y(sample.pressure));
    dot.setAttribute('fill', low ? 'var(--orange)' : 'var(--blue)');
    find('[data-elapsed]').setAttribute('points', pressurePoints.slice(0, frame + 1).join(' '));
    find('[data-volts]').setAttribute('points', waveform.points(v).join(' '));
    find('[data-amps]').setAttribute('points', waveform.points(a).join(' '));
  }

  function seek(index) {
    clearInterval(timer);
    timer = null;
    frame = index;
    play.classList.remove('hs-playing');
    play.textContent = frame === last ? 'Replay' : 'Play';
    update();
  }
  play.onclick = () => {
    if (timer !== null) return seek(frame);
    if (frame === last) seek(0);
    play.classList.add('hs-playing');
    play.textContent = 'Pause';
    timer = setInterval(() => {
      if (document.hidden || !root.getClientRects().length) return seek(frame);
      if (++frame === last) return seek(last);
      update();
    }, 1000 / rate);
  };
  slider.oninput = () => seek(Number(slider.value));
  find('[data-reset]').onclick = () => seek(0);
  find('[data-jump]').onclick = () => seek(8 * rate);
  layout();
  seek(0);
  new ResizeObserver(layout).observe(trace);
}
