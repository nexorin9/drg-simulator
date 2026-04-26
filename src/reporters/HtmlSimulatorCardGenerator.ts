/**
 * HTML 模拟卡生成器
 * 生成可视化的 DRG 模拟结果卡片 HTML 页面
 */

import * as fs from 'fs';
import * as path from 'path';
import { WhatIfResult, PatientCase } from '../types';

export interface HtmlCardConfig {
  outputPath?: string;
  templatePath?: string;
  title?: string;
}

export interface PatientInfo {
  patientId?: string;
  gender: string;
  age: number;
  admissionType: string;
  mainDiagnosis: string;
  secondaryDiagnoses: string[];
  surgeries: string[];
}

/**
 * 生成 HTML 模拟结果卡片
 */
export class HtmlSimulatorCardGenerator {
  private outputPath: string;
  private templatePath: string;
  private title: string;

  constructor(config: HtmlCardConfig = {}) {
    this.outputPath = config.outputPath || './output';
    this.templatePath = config.templatePath || path.join(__dirname, '../../templates/simulator-card.ejs');
    this.title = config.title || 'DRG 分组模拟结果';
  }

  /**
   * 生成 HTML 报告
   * @param patientInfo 患者信息
   * @param results What-if 结果列表
   * @param cityName 地市名称
   * @returns 生成的 HTML 文件路径
   */
  async generate(
    patientInfo: PatientInfo,
    results: WhatIfResult[],
    cityName: string
  ): Promise<string> {
    // 确保输出目录存在
    if (!fs.existsSync(this.outputPath)) {
      fs.mkdirSync(this.outputPath, { recursive: true });
    }

    // 生成文件名（使用时间戳）
    const timestamp = new Date().toISOString().replace(/[:.]/g, '-');
    const outputFile = path.join(this.outputPath, `drg-sim-${timestamp}.html`);

    // 准备数据
    const scenarios = results.map((r, index) => ({
      index: index + 1,
      id: r.scenarioId,
      name: r.scenarioName,
      mainDiagnosis: `${r.mainDiagnosis.code} ${r.mainDiagnosis.name}`,
      surgeries: r.surgeries.map(s => `${s.code} ${s.name}`).join('；') || '无',
      adrgCode: r.gradingResult.adrg?.code || 'N/A',
      adrgName: r.gradingResult.adrg?.name || '未匹配',
      drgCode: r.gradingResult.drg?.code || r.gradingResult.adrg?.code || 'N/A',
      drgName: r.gradingResult.drg?.name || r.gradingResult.adrg?.name || '未匹配',
      mdcCode: r.gradingResult.mdc?.code || 'N/A',
      mdcName: r.gradingResult.mdc?.name || '未匹配',
      payment: r.estimatedPayment.toFixed(2),
      rank: r.rankInGroup || 0,
      total: r.totalInGroup || 0,
      savings: r.savings !== undefined ? r.savings.toFixed(2) : null,
      status: this.getStatus(r),
      statusText: this.getStatusText(r),
      rankPercent: r.totalInGroup && r.rankInGroup
        ? ((r.rankInGroup / r.totalInGroup) * 100).toFixed(1)
        : '0'
    }));

    // 计算统计数据
    const payments = results.map(r => r.estimatedPayment);
    const minPayment = Math.min(...payments);
    const maxPayment = Math.max(...payments);
    const avgPayment = payments.reduce((a, b) => a + b, 0) / payments.length;

    // 找出最优方案
    const bestIndex = results.findIndex(r => r.estimatedPayment === minPayment);
    const baselineIndex = 0;

    // 渲染 HTML
    const html = await this.renderHtml({
      title: this.title,
      cityName,
      patientInfo,
      scenarios,
      baselineIndex,
      bestIndex,
      stats: {
        minPayment: minPayment.toFixed(2),
        maxPayment: maxPayment.toFixed(2),
        avgPayment: avgPayment.toFixed(2),
        scenarioCount: results.length
      }
    });

    // 写入文件
    fs.writeFileSync(outputFile, html, 'utf-8');

    return outputFile;
  }

  /**
   * 渲染 HTML 模板
   */
  private async renderHtml(data: any): Promise<string> {
    // 检查模板是否存在
    if (!fs.existsSync(this.templatePath)) {
      // 如果模板不存在，使用内联模板
      return this.getInlineTemplate(data);
    }

    try {
      const ejs = require('ejs');
      const template = fs.readFileSync(this.templatePath, 'utf-8');
      return ejs.render(template, data);
    } catch (error) {
      console.warn('EJS 模板渲染失败，使用内联模板:', error);
      return this.getInlineTemplate(data);
    }
  }

  /**
   * 获取状态标签
   */
  private getStatus(result: WhatIfResult): 'success' | 'warning' | 'danger' | 'info' {
    if (!result.gradingResult.success) return 'danger';
    if (result.savings !== undefined && result.savings > 0) return 'success';
    if (result.savings !== undefined && result.savings < 0) return 'warning';
    return 'info';
  }

  /**
   * 获取状态文本
   */
  private getStatusText(result: WhatIfResult): string {
    if (!result.gradingResult.success) return '分组失败';
    if (result.savings !== undefined && result.savings > 0) return '节省';
    if (result.savings !== undefined && result.savings < 0) return '超支';
    return '基线';
  }

  /**
   * 内联 HTML 模板（当 EJS 模板文件不存在时使用）
   */
  private getInlineTemplate(data: any): string {
    const {
      title, cityName, patientInfo, scenarios, baselineIndex, bestIndex, stats
    } = data;

    const scenarioRows = scenarios.map((s: any) => `
      <tr class="${s.index === bestIndex + 1 ? 'best-row' : ''} ${s.index === baselineIndex + 1 ? 'baseline-row' : ''}">
        <td>${s.index}</td>
        <td><strong>${s.name}</strong></td>
        <td>${s.mainDiagnosis}</td>
        <td>${s.surgeries}</td>
        <td><span class="drg-badge">${s.drgCode}</span> ${s.drgName}</td>
        <td><span class="mdc-badge">${s.mdcCode}</span></td>
        <td class="payment-cell">¥${s.payment}</td>
        <td>${s.rank}/${s.total} <span class="rank-percent">(${s.rankPercent}%)</span></td>
        <td>
          ${s.savings !== null ? `
            <span class="savings ${parseFloat(s.savings) >= 0 ? 'positive' : 'negative'}">
              ${parseFloat(s.savings) >= 0 ? '+' : ''}¥${s.savings}
            </span>
          ` : '<span class="baseline-tag">基线</span>'}
        </td>
        <td><span class="status-badge status-${s.status}">${s.statusText}</span></td>
      </tr>
    `).join('');

    return `<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>${title} - ${cityName}</title>
  <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
  <style>
    * { margin: 0; padding: 0; box-sizing: border-box; }
    body {
      font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
      background: #f5f7fa;
      color: #333;
      padding: 20px;
    }
    .container { max-width: 1400px; margin: 0 auto; }
    .header {
      background: linear-gradient(135deg, #1890ff 0%, #096dd9 100%);
      color: white;
      padding: 24px;
      border-radius: 12px;
      margin-bottom: 24px;
    }
    .header h1 { font-size: 24px; margin-bottom: 8px; }
    .header .subtitle { opacity: 0.9; font-size: 14px; }
    .card {
      background: white;
      border-radius: 12px;
      padding: 20px;
      margin-bottom: 20px;
      box-shadow: 0 2px 8px rgba(0,0,0,0.08);
    }
    .card-title {
      font-size: 16px;
      font-weight: 600;
      color: #1890ff;
      margin-bottom: 16px;
      padding-bottom: 12px;
      border-bottom: 1px solid #e8e8e8;
    }
    .patient-info {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
      gap: 12px;
    }
    .info-item {
      display: flex;
      flex-direction: column;
      gap: 4px;
    }
    .info-label { font-size: 12px; color: #999; }
    .info-value { font-size: 14px; font-weight: 500; }
    table {
      width: 100%;
      border-collapse: collapse;
      font-size: 13px;
    }
    th {
      background: #fafafa;
      padding: 12px 8px;
      text-align: left;
      font-weight: 600;
      color: #666;
      border-bottom: 2px solid #e8e8e8;
      position: sticky;
      top: 0;
    }
    td {
      padding: 12px 8px;
      border-bottom: 1px solid #f0f0f0;
      vertical-align: middle;
    }
    tr:hover { background: #fafafa; }
    tr.best-row { background: #f6ffed; }
    tr.best-row:hover { background: #e6fff0; }
    tr.baseline-row { background: #fffbe6; }
    tr.baseline-row:hover { background: #fff7cc; }
    .drg-badge, .mdc-badge {
      display: inline-block;
      padding: 2px 8px;
      border-radius: 4px;
      font-size: 12px;
      font-weight: 600;
    }
    .drg-badge { background: #e6f7ff; color: #1890ff; }
    .mdc-badge { background: #f0f5ff; color: #597ef7; }
    .payment-cell {
      font-size: 16px;
      font-weight: 700;
      color: #fa8c16;
    }
    .rank-percent { color: #999; font-size: 11px; }
    .savings {
      font-weight: 600;
      font-size: 14px;
    }
    .savings.positive { color: #52c41a; }
    .savings.negative { color: #ff4d4f; }
    .baseline-tag {
      background: #fff7e6;
      color: #fa8c16;
      padding: 2px 6px;
      border-radius: 4px;
      font-size: 11px;
    }
    .status-badge {
      display: inline-block;
      padding: 2px 8px;
      border-radius: 4px;
      font-size: 12px;
    }
    .status-success { background: #f6ffed; color: #52c41a; }
    .status-warning { background: #fff7e6; color: #fa8c16; }
    .status-danger { background: #fff2f0; color: #ff4d4f; }
    .status-info { background: #e6f7ff; color: #1890ff; }
    .stats-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
      gap: 16px;
    }
    .stat-item {
      background: #fafafa;
      padding: 16px;
      border-radius: 8px;
      text-align: center;
    }
    .stat-value {
      font-size: 24px;
      font-weight: 700;
      color: #1890ff;
    }
    .stat-label { font-size: 12px; color: #999; margin-top: 4px; }
    .chart-container { height: 350px; }
    .footer {
      text-align: center;
      color: #999;
      font-size: 12px;
      margin-top: 24px;
      padding-top: 16px;
      border-top: 1px solid #e8e8e8;
    }
    .summary-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
      gap: 16px;
      margin-bottom: 20px;
    }
    .summary-card {
      background: white;
      border-radius: 12px;
      padding: 16px;
      box-shadow: 0 2px 8px rgba(0,0,0,0.08);
    }
    .summary-card.best {
      border: 2px solid #52c41a;
    }
    .summary-card h3 {
      font-size: 14px;
      color: #666;
      margin-bottom: 8px;
    }
    .summary-card .value {
      font-size: 20px;
      font-weight: 700;
      color: #333;
    }
    .summary-card .detail {
      font-size: 12px;
      color: #999;
      margin-top: 4px;
    }
    .best-indicator {
      display: inline-block;
      background: #52c41a;
      color: white;
      padding: 2px 8px;
      border-radius: 4px;
      font-size: 11px;
      margin-left: 8px;
    }
    @media print {
      body { background: white; }
      .card { box-shadow: none; border: 1px solid #e8e8e8; }
    }
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1>🏥 ${title}</h1>
      <div class="subtitle">地市：${cityName} | 生成时间：${new Date().toLocaleString('zh-CN')}</div>
    </div>

    <div class="card">
      <div class="card-title">👤 患者基本信息</div>
      <div class="patient-info">
        <div class="info-item">
          <span class="info-label">患者ID</span>
          <span class="info-value">${patientInfo.patientId || '未提供'}</span>
        </div>
        <div class="info-item">
          <span class="info-label">性别</span>
          <span class="info-value">${patientInfo.gender === 'M' ? '男' : '女'}</span>
        </div>
        <div class="info-item">
          <span class="info-label">年龄</span>
          <span class="info-value">${patientInfo.age} 岁</span>
        </div>
        <div class="info-item">
          <span class="info-label">入院类型</span>
          <span class="info-value">
            ${patientInfo.admissionType === 'emergency' ? '急诊' :
              patientInfo.admissionType === 'urgent' ? '急症' : '择期'}
          </span>
        </div>
        <div class="info-item">
          <span class="info-label">主诊断</span>
          <span class="info-value">${patientInfo.mainDiagnosis}</span>
        </div>
        <div class="info-item">
          <span class="info-label">其他诊断</span>
          <span class="info-value">${patientInfo.secondaryDiagnoses.length > 0 ? patientInfo.secondaryDiagnoses.join('；') : '无'}</span>
        </div>
        <div class="info-item">
          <span class="info-label">手术操作</span>
          <span class="info-value">${patientInfo.surgeries.length > 0 ? patientInfo.surgeries.join('；') : '无'}</span>
        </div>
      </div>
    </div>

    <div class="summary-grid">
      <div class="summary-card">
        <h3>💰 最低支付额</h3>
        <div class="value" style="color: #52c41a;">¥${stats.minPayment}</div>
        <div class="detail">${scenarios.find((s: any) => s.payment === stats.minPayment)?.name || ''}</div>
      </div>
      <div class="summary-card">
        <h3>📈 平均支付额</h3>
        <div class="value">¥${stats.avgPayment}</div>
        <div class="detail">共 ${stats.scenarioCount} 个方案</div>
      </div>
      <div class="summary-card ${bestIndex >= 0 && scenarios[bestIndex]?.savings > 0 ? 'best' : ''}">
        <h3>🏆 最优方案</h3>
        <div class="value">${scenarios[bestIndex]?.name || 'N/A'}</div>
        ${scenarios[bestIndex]?.savings > 0 ? '<span class="best-indicator">推荐</span>' : ''}
        <div class="detail">${scenarios[bestIndex] ? 'DRG: ' + scenarios[bestIndex].drgCode : ''}</div>
      </div>
    </div>

    <div class="card">
      <div class="card-title">📊 方案对比详情</div>
      <div style="overflow-x: auto;">
        <table>
          <thead>
            <tr>
              <th>#</th>
              <th>方案名称</th>
              <th>主诊断</th>
              <th>手术操作</th>
              <th>DRG</th>
              <th>MDC</th>
              <th>支付额</th>
              <th>组内排名</th>
              <th>与基线对比</th>
              <th>状态</th>
            </tr>
          </thead>
          <tbody>
            ${scenarioRows}
          </tbody>
        </table>
      </div>
    </div>

    <div class="card">
      <div class="card-title">📉 支付额对比图</div>
      <div id="chart" class="chart-container"></div>
    </div>

    <div class="footer">
      DRG 实时分组模拟器 | 仅供临床参考，实际分组以医保结算为准
    </div>
  </div>

  <script>
    // 初始化 ECharts
    const chart = echarts.init(document.getElementById('chart'));

    const option = {
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'shadow' },
        formatter: function(params) {
          const data = params[0];
          return '<strong>' + data.name + '</strong><br/>' +
                 '支付额: ¥' + data.value.toLocaleString();
        }
      },
      grid: {
        left: '3%',
        right: '4%',
        bottom: '3%',
        containLabel: true
      },
      xAxis: {
        type: 'category',
        data: ${JSON.stringify(scenarios.map((s: any) => s.name))},
        axisLabel: { interval: 0, rotate: 0, fontSize: 11 }
      },
      yAxis: {
        type: 'value',
        name: '支付额（元）',
        axisLabel: {
          formatter: function(value) {
            return '¥' + value.toLocaleString();
          }
        }
      },
      series: [{
        type: 'bar',
        data: ${JSON.stringify(scenarios.map((s: any) => ({
          value: parseFloat(s.payment),
          itemStyle: {
            color: s.index === bestIndex + 1 ? '#52c41a' :
                    s.index === baselineIndex + 1 ? '#fa8c16' : '#1890ff'
          }
        })))},
        barWidth: '50%',
        label: {
          show: true,
          position: 'top',
          formatter: '¥{c}'
        },
        markLine: {
          silent: true,
          data: [{
            type: 'average',
            name: '平均值',
            lineStyle: { color: '#999', type: 'dashed' },
            label: { formatter: '均值 ¥{c}' }
          }]
        }
      }],
      animation: true
    };

    chart.setOption(option);

    // 响应窗口大小变化
    window.addEventListener('resize', function() {
      chart.resize();
    });
  </script>
</body>
</html>`;
  }
}