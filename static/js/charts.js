/**
 * ECharts 数据可视化面板
 */
class ChartManager {
  constructor() {
    this.charts = {};
  }

  /** 初始化距离衰减图(热辐射/超压/浓度) */
  initFluxChart(domId) {
    const el = document.getElementById(domId);
    if (!el) return;
    const chart = echarts.init(el, 'dark');
    chart.clear(); // 清空旧配置
    chart.setOption({
      backgroundColor: 'transparent',
      grid: { top: 30, right: 15, bottom: 28, left: 45 },
      tooltip: {
        trigger: 'axis',
        backgroundColor: 'rgba(10,14,26,0.95)',
        borderColor: '#22d3ee',
        textStyle: { color: '#e2e8f0', fontSize: 12 },
        formatter: (params) => {
          const distance = params[0].axisValue;
          const val = params[0].data;
          const seriesName = params[0].seriesName || '指标值';
          return `<div style="padding:4px"><b style="color:#ef4444">距事故中心 ${distance}m</b><br/>${seriesName}: <b style="color:#22d3ee">${val.toFixed(2)}</b></div>`;
        }
      },
      xAxis: {
        type: 'category', data: [],
        axisLine: { lineStyle: { color: '#1e3a5a' } },
        axisLabel: { color: '#94a3b8', fontSize: 10 },
        name: '距离(m)', nameTextStyle: { color: '#94a3b8', fontSize: 10 },
      },
      yAxis: {
        type: 'value',
        axisLine: { lineStyle: { color: '#1e3a5a' } },
        splitLine: { lineStyle: { color: '#1a2744' } },
        axisLabel: { color: '#94a3b8', fontSize: 10 },
        name: '值', nameTextStyle: { color: '#94a3b8', fontSize: 10 },
      },
      series: [{
        name: '衰减值',
        type: 'line', smooth: true, data: [],
        lineStyle: { color: '#ef4444', width: 2 },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(239,68,68,0.35)' },
            { offset: 1, color: 'rgba(239,68,68,0.02)' },
          ]),
        },
        itemStyle: { color: '#ef4444' },
      }],
    }, true);
    this.charts[domId] = chart;
    window.addEventListener('resize', () => chart.resize());
  }

  /** 更新距离衰减图 */
  updateFluxChart(domId, distMap, opts = {}) {
    const chart = this.charts[domId];
    if (!chart) return;
    const dists = Object.keys(distMap).map(Number).sort((a, b) => a - b);
    const vals = dists.map(d => distMap[String(d)]);

    const color = opts.color || '#ef4444';
    const fillRgba = color === '#10b981' ? '16,185,129' : (color === '#f97316' ? '249,115,22' : '239,68,68');

    chart.setOption({
      yAxis: { name: opts.yName || '值' },
      series: [{
        name: opts.title || '衰减值',
        data: vals,
        lineStyle: { color: color, width: 2 },
        itemStyle: { color: color },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: `rgba(${fillRgba},0.35)` },
            { offset: 1, color: `rgba(${fillRgba},0.02)` },
          ]),
        }
      }],
      xAxis: { data: dists },
    });
  }

  /** 初始化风险区域雷达图 */
  initRadarChart(domId) {
    const el = document.getElementById(domId);
    if (!el) return;
    const chart = echarts.init(el, 'dark');
    chart.clear();
    chart.setOption({
      backgroundColor: 'transparent',
      radar: {
        indicator: [
          { name: '死亡半径(致死阈值)', max: 500 },
          { name: '重伤半径(重度烧伤/冲击)', max: 500 },
          { name: '轻伤半径(轻度疼痛)', max: 500 },
          { name: '财产损失(设备损坏边界)', max: 500 },
        ],
        axisName: { color: '#94a3b8', fontSize: 10 },
        splitLine: { lineStyle: { color: '#1a2744' } },
        splitArea: { areaStyle: { color: ['rgba(10,14,26,0.6)', 'rgba(20,30,50,0.4)'] } },
        axisLine: { lineStyle: { color: '#1e3a5a' } },
      },
      series: [{
        type: 'radar',
        data: [{
          value: [0, 0, 0, 0], name: '影响范围',
          areaStyle: { color: 'rgba(239,68,68,0.2)' },
          lineStyle: { color: '#ef4444' },
          itemStyle: { color: '#ef4444' },
        }],
      }],
    }, true);
    this.charts[domId] = chart;
    window.addEventListener('resize', () => chart.resize());
  }

  updateRadarChart(domId, death, serious, minor, property) {
    const chart = this.charts[domId];
    if (!chart) return;
    const mx = Math.max(death, serious, minor, property, 50) * 1.3;
    chart.setOption({
      radar: {
        indicator: [
          { name: '死亡半径(m)', max: mx },
          { name: '重伤半径(m)', max: mx },
          { name: '轻伤半径(m)', max: mx },
          { name: '财产损失(m)', max: mx },
        ],
      },
      series: [{ data: [{ value: [death, serious, minor, property] }] }],
    });
  }

  /** 初始化时间线图 */
  initTimelineChart(domId) {
    const el = document.getElementById(domId);
    if (!el) return;
    const chart = echarts.init(el, 'dark');
    chart.clear();
    chart.setOption({
      backgroundColor: 'transparent',
      grid: { top: 25, right: 15, bottom: 28, left: 45 },
      tooltip: {
        trigger: 'axis',
        backgroundColor: 'rgba(10,14,26,0.95)',
        borderColor: '#22d3ee',
        textStyle: { color: '#e2e8f0', fontSize: 12 },
        formatter: (params) => {
          const t = params?.[0]?.axisValue;
          const lines = [`<div style="padding:4px;border-bottom:1px solid rgba(255,255,255,0.2);margin-bottom:6px"><b>事故发展第 ${t} 秒</b></div>`];
          params.forEach(p => {
            if (p.seriesName === '火势/泄漏强度') lines.push(`${p.marker} 源强度衰减: <b>${p.data.toFixed(3)}</b> (0~1)`);
            else if (p.seriesName === '瞬时影响范围') lines.push(`${p.marker} 瞬时影响半径: <b>${p.data.toFixed(1)}</b> m`);
            else lines.push(`${p.marker} ${p.seriesName}: ${p.data}`);
          });
          lines.push(`<div style="font-size:10px;color:#94a3b8;margin-top:4px">反映物理源喷发与质量的实时变化曲线</div>`);
          return lines.join('<br>');
        },
      },
      legend: {
        data: ['火势/泄漏强度', '瞬时影响范围'],
        textStyle: { color: '#94a3b8', fontSize: 10 },
        top: 0,
      },
      xAxis: {
        type: 'category', data: [],
        axisLine: { lineStyle: { color: '#1e3a5a' } },
        axisLabel: { color: '#94a3b8', fontSize: 10 },
        name: '时间(s)', nameTextStyle: { color: '#94a3b8', fontSize: 10 },
      },
      yAxis: [
        {
          type: 'value', position: 'left',
          axisLine: { lineStyle: { color: '#1e3a5a' } },
          splitLine: { lineStyle: { color: '#1a2744' } },
          axisLabel: { color: '#94a3b8', fontSize: 10 },
          name: '强度(0-1)',
          nameTextStyle: { color: '#94a3b8', fontSize: 10 },
        },
        {
          type: 'value', position: 'right',
          axisLine: { lineStyle: { color: '#1e3a5a' } },
          splitLine: { show: false },
          axisLabel: { color: '#94a3b8', fontSize: 10 },
          name: '半径(m)',
          nameTextStyle: { color: '#94a3b8', fontSize: 10 },
        },
      ],
      series: [
        {
          name: '火势/泄漏强度', type: 'line', smooth: true, data: [],
          lineStyle: { color: '#f97316', width: 2 },
          areaStyle: {
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: 'rgba(249,115,22,0.3)' },
              { offset: 1, color: 'rgba(249,115,22,0.02)' },
            ]),
          },
          itemStyle: { color: '#f97316' },
        },
        {
          name: '瞬时影响范围', type: 'line', smooth: true, yAxisIndex: 1, data: [],
          lineStyle: { color: '#22d3ee', width: 2 },
          itemStyle: { color: '#22d3ee' },
        },
      ],
    }, true);
    this.charts[domId] = chart;
    window.addEventListener('resize', () => chart.resize());
  }

  updateTimelineChart(domId, timeline) {
    const chart = this.charts[domId];
    if (!chart) return;
    const times = timeline.map(f => f.t);
    const intensity = timeline.map(f => f.fire_intensity);
    const spread = timeline.map(f => f.spread_radius);
    chart.setOption({
      xAxis: { data: times },
      series: [
        { name: '火势强度', data: intensity },
        { name: '扩散半径', data: spread },
      ],
    });
  }

  resizeAll() {
    Object.values(this.charts).forEach(c => c.resize());
  }
}
