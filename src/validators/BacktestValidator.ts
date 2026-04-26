/**
 * 回测验证模块
 * 使用历史病案首页数据（脱敏）验证模拟器的分组准确性
 */

import * as fs from 'fs';
import * as path from 'path';
import { WhatIfEngine } from '../engines/WhatIfEngine';
import { PatientCase, GradingResult, BacktestResult, TypicalError } from '../types';

export interface HistoricalCase {
  caseId: string;
  patientCase: PatientCase;
  expectedDrg: string;      // 期望的 DRG 编码
  expectedAdrg?: string;    // 期望的 ADRG 编码（可选）
  notes?: string;           // 备注说明
}

export interface BacktestConfig {
  dataPath?: string;
  adrgRuleFile?: string;
  paymentStandardFile?: string;
  cityCode?: string;
  accuracyThreshold?: number; // 准确率阈值，默认 0.85
}

interface CaseValidationResult {
  caseId: string;
  success: boolean;
  expectedDrg: string;
  actualDrg: string;
  expectedAdrg?: string;
  actualAdrg?: string;
  errorType: 'match' | 'mismatch' | 'ungrouped' | 'error';
  errorMessage?: string;
  paymentError?: number;
}

/**
 * 回测验证器
 * 使用历史病案数据验证 DRG 分组准确性
 */
export class BacktestValidator {
  private engine: WhatIfEngine;
  private dataPath: string;
  private cityCode: string;
  private accuracyThreshold: number;

  constructor(config: BacktestConfig = {}) {
    this.dataPath = config.dataPath || './data';
    this.cityCode = config.cityCode || 'FZS';
    this.accuracyThreshold = config.accuracyThreshold || 0.85;

    this.engine = new WhatIfEngine({
      dataPath: this.dataPath,
      cityCode: this.cityCode
    });
  }

  /**
   * 初始化验证器，加载规则表和支付标准
   */
  async initialize(
    adrgRuleFile: string = 'adrg-rules-sample.csv',
    paymentStandardFile: string = 'drg-payment-standards-sample.csv'
  ): Promise<void> {
    await this.engine.initialize(adrgRuleFile, paymentStandardFile);
  }

  /**
   * 加载历史病例数据
   */
  async loadHistoricalCases(filePath: string): Promise<HistoricalCase[]> {
    const fullPath = path.resolve(this.dataPath, filePath);

    if (!fs.existsSync(fullPath)) {
      throw new Error(`历史病例文件不存在: ${fullPath}`);
    }

    const content = fs.readFileSync(fullPath, 'utf-8');
    const data = JSON.parse(content);

    if (!Array.isArray(data)) {
      throw new Error('历史病例数据格式错误：应为数组');
    }

    return data as HistoricalCase[];
  }

  /**
   * 运行回测验证
   */
  async runBacktest(historicalCases: HistoricalCase[]): Promise<BacktestResult> {
    const validationResults: CaseValidationResult[] = [];

    for (const historicalCase of historicalCases) {
      const result = await this.validateCase(historicalCase);
      validationResults.push(result);
    }

    return this.calculateBacktestResult(validationResults);
  }

  /**
   * 验证单个病例
   */
  private async validateCase(historicalCase: HistoricalCase): Promise<CaseValidationResult> {
    try {
      const { caseId, patientCase, expectedDrg, expectedAdrg } = historicalCase;

      // 使用 WhatIfEngine 进行分组
      const scenarios = [{
        id: 'backtest',
        name: '回测验证',
        mainDiagnosis: patientCase.mainDiagnosis,
        surgeries: patientCase.surgeries || [],
        secondaryDiagnoses: patientCase.secondaryDiagnoses
      }];

      const whatIfResults = await this.engine.runWhatIf({
        patientCase,
        scenarios
      });

      if (whatIfResults.length === 0 || !whatIfResults[0].gradingResult.success) {
        return {
          caseId,
          success: false,
          expectedDrg,
          actualDrg: '',
          expectedAdrg,
          actualAdrg: '',
          errorType: 'ungrouped',
          errorMessage: '无法进行 DRG 分组'
        };
      }

      const actualDrg = whatIfResults[0].gradingResult.drg?.code || '';
      const actualAdrg = whatIfResults[0].gradingResult.adrg?.code || '';

      // 检查 DRG 是否匹配
      if (actualDrg === expectedDrg) {
        return {
          caseId,
          success: true,
          expectedDrg,
          actualDrg,
          expectedAdrg,
          actualAdrg,
          errorType: 'match'
        };
      }

      // DRG 不匹配，检查 ADRG 是否匹配
      if (expectedAdrg && actualAdrg === expectedAdrg) {
        return {
          caseId,
          success: true,
          expectedDrg,
          actualDrg,
          expectedAdrg,
          actualAdrg,
          errorType: 'match',
          errorMessage: `DRG 编码不同但 ADRG 匹配 (期望 ADRG: ${expectedAdrg})`
        };
      }

      // 完全不匹配
      return {
        caseId,
        success: false,
        expectedDrg,
        actualDrg,
        expectedAdrg,
        actualAdrg,
        errorType: 'mismatch',
        errorMessage: this.generateMismatchMessage(expectedDrg, actualDrg, expectedAdrg, actualAdrg)
      };

    } catch (error) {
      return {
        caseId: historicalCase.caseId,
        success: false,
        expectedDrg: historicalCase.expectedDrg,
        actualDrg: '',
        expectedAdrg: historicalCase.expectedAdrg,
        actualAdrg: '',
        errorType: 'error',
        errorMessage: error instanceof Error ? error.message : '未知错误'
      };
    }
  }

  /**
   * 生成不匹配错误消息
   */
  private generateMismatchMessage(
    expectedDrg: string,
    actualDrg: string,
    expectedAdrg?: string,
    actualAdrg?: string
  ): string {
    const parts: string[] = [];

    if (expectedAdrg && actualAdrg && expectedAdrg !== actualAdrg) {
      parts.push(`ADRG 不匹配: 期望 ${expectedAdrg}, 实际 ${actualAdrg}`);
    }

    parts.push(`DRG 不匹配: 期望 ${expectedDrg}, 实际 ${actualDrg}`);

    return parts.join('; ');
  }

  /**
   * 计算回测结果统计
   */
  private calculateBacktestResult(validationResults: CaseValidationResult[]): BacktestResult {
    const totalCases = validationResults.length;
    const matchedCases = validationResults.filter(r => r.errorType === 'match').length;
    const accuracy = totalCases > 0 ? matchedCases / totalCases : 0;

    // 计算支付误差
    const paymentErrors: number[] = [];
    for (const result of validationResults) {
      if (result.paymentError !== undefined) {
        paymentErrors.push(result.paymentError);
      }
    }

    const averageError = paymentErrors.length > 0
      ? paymentErrors.reduce((a, b) => a + Math.abs(b), 0) / paymentErrors.length
      : 0;

    // 统计错误分布
    const errorDistribution: { [key: string]: number } = {};
    for (const result of validationResults) {
      const key = result.errorType;
      errorDistribution[key] = (errorDistribution[key] || 0) + 1;
    }

    // 提取典型错误案例
    const typicalErrors: TypicalError[] = validationResults
      .filter(r => r.errorType === 'mismatch' || r.errorType === 'error')
      .slice(0, 10) // 最多取 10 个
      .map(r => ({
        caseId: r.caseId,
        expectedDrg: r.expectedDrg,
        actualDrg: r.actualDrg,
        errorType: r.errorType,
        description: r.errorMessage || ''
      }));

    return {
      totalCases,
      matchedCases,
      accuracy,
      averageError,
      errorDistribution,
      typicalErrors
    };
  }

  /**
   * 格式化回测结果为文本报告
   */
  formatAsReport(result: BacktestResult): string {
    const lines: string[] = [];

    lines.push('='.repeat(70));
    lines.push('DRG 分组回测验证报告');
    lines.push('='.repeat(70));
    lines.push('');

    lines.push(`总病例数: ${result.totalCases}`);
    lines.push(`匹配病例数: ${result.matchedCases}`);
    lines.push(`准确率: ${(result.accuracy * 100).toFixed(2)}%`);
    lines.push(`是否达标: ${result.accuracy >= this.accuracyThreshold ? '是' : '否'} (阈值: ${(this.accuracyThreshold * 100).toFixed(0)}%)`);
    lines.push('');

    if (result.averageError > 0) {
      lines.push(`平均支付误差: ${result.averageError.toFixed(2)} 元`);
      lines.push('');
    }

    lines.push('错误分布:');
    for (const [type, count] of Object.entries(result.errorDistribution)) {
      const typeName = type === 'match' ? '匹配' :
                       type === 'mismatch' ? '不匹配' :
                       type === 'ungrouped' ? '未分组' : '错误';
      lines.push(`  ${typeName}: ${count}`);
    }
    lines.push('');

    if (result.typicalErrors.length > 0) {
      lines.push('典型错误案例 (前 10):');
      lines.push('-'.repeat(70));
      lines.push(`${'病例ID'.padEnd(10)}${'期望DRG'.padEnd(12)}${'实际DRG'.padEnd(12)}${'错误类型'.padEnd(10)}说明`);
      lines.push('-'.repeat(70));

      for (const error of result.typicalErrors) {
        const errorTypeName = error.errorType === 'mismatch' ? '不匹配' :
                              error.errorType === 'error' ? '错误' : '其他';
        lines.push(
          `${error.caseId.padEnd(10)}${error.expectedDrg.padEnd(12)}${error.actualDrg.padEnd(12)}${errorTypeName.padEnd(10)}${error.description.substring(0, 30)}`
        );
      }
      lines.push('');
    }

    lines.push('='.repeat(70));

    return lines.join('\n');
  }

  /**
   * 格式化回测结果为 JSON
   */
  formatAsJson(result: BacktestResult): string {
    return JSON.stringify(result, null, 2);
  }

  /**
   * 获取准确率是否达标
   */
  isAccuracyThresholdMet(result: BacktestResult): boolean {
    return result.accuracy >= this.accuracyThreshold;
  }
}
