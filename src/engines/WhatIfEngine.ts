/**
 * What-if 分组推理引擎
 * 输入患者信息和候选诊断/手术组合列表，输出每个组合的 DRG 分组结果、支付额、组内排名
 */

import { DrgGrouper } from '../classifiers/DrgGrouper';
import {
  PatientCase,
  WhatIfInput,
  WhatIfScenario,
  WhatIfResult,
  GradingResult,
  IcdCode
} from '../types';

export interface WhatIfEngineConfig {
  dataPath?: string;
  adrgRuleFile?: string;
  paymentStandardFile?: string;
  cityCode?: string;
}

/**
 * What-if 引擎
 * 核心功能：多方案并行推理、结果排序和比较、输出格式化
 */
export class WhatIfEngine {
  private drgGrouper: DrgGrouper;
  private dataPath: string;
  private cityCode: string;

  constructor(config: WhatIfEngineConfig = {}) {
    this.dataPath = config.dataPath || './data';
    this.cityCode = config.cityCode || 'FZS';
    this.drgGrouper = new DrgGrouper({
      dataPath: this.dataPath,
      cityCode: this.cityCode
    });
  }

  /**
   * 初始化引擎，加载规则表和支付标准
   */
  async initialize(
    adrgRuleFile: string = 'adrg-rules-sample.csv',
    paymentStandardFile: string = 'drg-payment-standards-sample.csv'
  ): Promise<void> {
    await this.drgGrouper.initialize(adrgRuleFile, paymentStandardFile);
  }

  /**
   * 执行 What-if 分析
   * @param input What-if 输入（包含患者信息和候选方案）
   * @returns 各方案的分级结果列表
   */
  async runWhatIf(input: WhatIfInput): Promise<WhatIfResult[]> {
    const { patientCase, scenarios } = input;
    const results: WhatIfResult[] = [];

    // 逐个处理每个场景
    for (const scenario of scenarios) {
      const scenarioResult = await this.evaluateScenario(
        patientCase,
        scenario
      );
      results.push(scenarioResult);
    }

    // 计算与基线方案相比的节省金额（以第一个方案为基线）
    if (results.length > 1 && results[0].estimatedPayment > 0) {
      const baselinePayment = results[0].estimatedPayment;
      for (let i = 1; i < results.length; i++) {
        results[i].savings = baselinePayment - results[i].estimatedPayment;
      }
    }

    return results;
  }

  /**
   * 评估单个场景
   */
  private async evaluateScenario(
    patientCase: PatientCase,
    scenario: WhatIfScenario
  ): Promise<WhatIfResult> {
    // 构建用于分组的患者病例（使用场景中的诊断和手术覆盖原病例）
    const scenarioCase: PatientCase = {
      ...patientCase,
      mainDiagnosis: scenario.mainDiagnosis,
      surgeries: scenario.surgeries,
      secondaryDiagnoses: scenario.secondaryDiagnoses || patientCase.secondaryDiagnoses || []
    };

    // 执行 DRG 分组
    const gradingResult = await this.drgGrouper.group(scenarioCase);

    return {
      scenarioId: scenario.id,
      scenarioName: scenario.name,
      mainDiagnosis: scenario.mainDiagnosis,
      surgeries: scenario.surgeries,
      gradingResult,
      estimatedPayment: gradingResult.payment || 0,
      rankInGroup: gradingResult.rankInGroup || 0,
      totalInGroup: gradingResult.totalInGroup || 0
    };
  }

  /**
   * 对结果进行排序（按支付额升序/降序、按组内排名）
   */
  sortResults(
    results: WhatIfResult[],
    sortBy: 'payment-asc' | 'payment-desc' | 'rank-asc' | 'rank-desc' = 'payment-asc'
  ): WhatIfResult[] {
    const sortedResults = [...results];

    switch (sortBy) {
      case 'payment-asc':
        sortedResults.sort((a, b) => a.estimatedPayment - b.estimatedPayment);
        break;
      case 'payment-desc':
        sortedResults.sort((a, b) => b.estimatedPayment - a.estimatedPayment);
        break;
      case 'rank-asc':
        sortedResults.sort((a, b) => a.rankInGroup - b.rankInGroup);
        break;
      case 'rank-desc':
        sortedResults.sort((a, b) => b.rankInGroup - a.rankInGroup);
        break;
    }

    return sortedResults;
  }

  /**
   * 格式化输出为文本表格
   */
  formatAsTable(results: WhatIfResult[]): string {
    const lines: string[] = [];
    lines.push('='.repeat(80));
    lines.push('What-if DRG 分组模拟结果');
    lines.push('='.repeat(80));
    lines.push('');

    // 表头
    lines.push(
      `${'方案ID'.padEnd(10)}${'方案名称'.padEnd(20)}${'DRG编码'.padEnd(10)}${'支付额'.padEnd(12)}${'组内排名'.padEnd(12)}${'总病例数'.padEnd(10)}`
    );
    lines.push('-'.repeat(80));

    // 数据行
    for (const result of results) {
      const drgCode = result.gradingResult.drg?.code || result.gradingResult.adrg?.code || 'N/A';
      lines.push(
        `${result.scenarioId.padEnd(10)}${result.scenarioName.padEnd(20)}${drgCode.padEnd(10)}` +
        `${result.estimatedPayment.toFixed(2).padEnd(12)}${result.rankInGroup.toString().padEnd(12)}${result.totalInGroup.toString().padEnd(10)}`
      );
    }

    lines.push('');
    lines.push('='.repeat(80));

    return lines.join('\n');
  }

  /**
   * 格式化输出为 JSON
   */
  formatAsJson(results: WhatIfResult[]): string {
    return JSON.stringify(results, null, 2);
  }

  /**
   * 格式化输出为 CSV
   */
  formatAsCsv(results: WhatIfResult[]): string {
    const headers = [
      '方案ID',
      '方案名称',
      '主诊断编码',
      '主诊断名称',
      '手术编码',
      'DRG编码',
      'DRG名称',
      '估计支付额',
      '组内排名',
      '总病例数',
      '节省金额'
    ];

    const lines: string[] = [headers.join(',')];

    for (const result of results) {
      const surgeryCodes = result.surgeries.map(s => s.code).join(';');
      const drgCode = result.gradingResult.drg?.code || result.gradingResult.adrg?.code || '';
      const drgName = result.gradingResult.drg?.name || result.gradingResult.adrg?.name || '';

      lines.push([
        result.scenarioId,
        `"${result.scenarioName}"`,
        result.mainDiagnosis.code,
        `"${result.mainDiagnosis.name}"`,
        `"${surgeryCodes}"`,
        drgCode,
        `"${drgName}"`,
        result.estimatedPayment.toFixed(2),
        result.rankInGroup,
        result.totalInGroup,
        result.savings?.toFixed(2) || ''
      ].join(','));
    }

    return lines.join('\n');
  }

  /**
   * 设置地市编码
   */
  setCityCode(cityCode: string): void {
    this.cityCode = cityCode;
    this.drgGrouper.setCityCode(cityCode);
  }

  /**
   * 获取支持的地市列表
   */
  getSupportedCities(): { cityCode: string; cityName: string }[] {
    return this.drgGrouper.getSupportedCities();
  }

  /**
   * 获取 DRG 分组器（用于测试或进一步扩展）
   */
  getDrgGrouper(): DrgGrouper {
    return this.drgGrouper;
  }
}