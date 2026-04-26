/**
 * ADRG 分组引擎
 * 输入主诊断+手术操作，输出匹配到的 ADRG 列表
 */

import { AdrgRuleLoader } from '../loaders/AdrgRuleLoader';
import { MdcClassifier } from './MdcClassifier';
import { PreMdcClassifier } from './PreMdcClassifier';
import { AdrgRule, IcdCode, GradingResult, ADRG } from '../types';
import { IcdRange } from '../types';

export interface AdrgGrouperConfig {
  dataPath?: string;
  adrgRuleFile?: string;
  usePreMdc?: boolean;
}

export class AdrgGrouper {
  private adrgLoader: AdrgRuleLoader;
  private mdcClassifier: MdcClassifier;
  private preMdcClassifier: PreMdcClassifier;
  private rules: AdrgRule[] = [];
  private usePreMdc: boolean;

  constructor(config: AdrgGrouperConfig = {}) {
    const dataPath = config.dataPath || './data';
    this.adrgLoader = new AdrgRuleLoader(dataPath);
    this.mdcClassifier = new MdcClassifier();
    this.preMdcClassifier = new PreMdcClassifier();
    this.usePreMdc = config.usePreMdc !== false; // 默认启用先期分组
  }

  /**
   * 初始化，加载规则表
   */
  async initialize(adrgRuleFile: string = 'adrg-rules-sample.csv'): Promise<void> {
    await this.adrgLoader.loadFromCsv(adrgRuleFile);
    this.rules = this.adrgLoader.getRules();
  }

  /**
   * 对患者病例进行 ADRG 分组
   * @param mainDiagnosis 主诊断
   * @param surgeries 手术操作列表
   * @param secondaryDiagnoses 其他诊断（用于排除条件判断）
   * @returns 匹配的 ADRG 规则列表
   */
  group(
    mainDiagnosis: IcdCode,
    surgeries: IcdCode[] = [],
    secondaryDiagnoses: IcdCode[] = []
  ): AdrgRule[] {
    if (this.rules.length === 0) {
      throw new Error('ADRG 规则表未加载，请先调用 initialize()');
    }

    const matchedRules: AdrgRule[] = [];
    const mainDiagnosisCode = mainDiagnosis.code;
    const surgeryCodes = surgeries.map(s => s.code);
    const allDiagnosisCodes = [mainDiagnosisCode, ...secondaryDiagnoses.map(d => d.code)];

    // 1. 首先检查是否匹配先期分组（仅当有手术操作时）
    let preMdcAdrg: AdrgRule | null = null;
    if (this.usePreMdc && surgeries.length > 0) {
      // PreMdcClassifier.classify(surgeries, diagnoses) - 手术在前，诊断在后
      // 只有当手术匹配先期分组规则时才触发先期分组
      const preMdcResult = this.preMdcClassifier.classify(surgeries, [mainDiagnosis, ...secondaryDiagnoses]);
      if (preMdcResult) {
        // getPreMdcMdcCode 需要 string 参数（preMdcCode），如 '00A'
        const preMdcCode = this.preMdcClassifier.getPreMdcMdcCode(preMdcResult.preMdcCode);
        if (preMdcCode) {
          // 先期分组有优先权，直接返回匹配的 ADRG
          preMdcAdrg = this.findAdrgByMdcAndSurgeries(preMdcCode, surgeryCodes);
          if (preMdcAdrg) {
            return [preMdcAdrg];
          }
        }
      }
    }

    // 2. 如果没有先期分组，按 MDC + 诊断/手术匹配
    // 首先获取主诊断对应的 MDC
    const mdcCode = this.mdcClassifier.getMdcCode(mainDiagnosis);
    if (!mdcCode) {
      return [];
    }

    // 查找该 MDC 下所有匹配的 ADRG
    const mdcRules = this.rules.filter(r => r.mdcCode === mdcCode);

    for (const rule of mdcRules) {
      if (this.matchesAdrgRule(rule, mainDiagnosisCode, surgeryCodes, allDiagnosisCodes)) {
        matchedRules.push(rule);
      }
    }

    return matchedRules;
  }

  /**
   * 检查是否匹配 ADRG 规则
   */
  private matchesAdrgRule(
    rule: AdrgRule,
    mainDiagnosisCode: string,
    surgeryCodes: string[],
    allDiagnosisCodes: string[]
  ): boolean {
    // 检查主诊断是否在范围内
    const diagnosisMatch = this.matchDiagnosisInRanges(mainDiagnosisCode, rule.mainDiagnosisRanges);
    if (!diagnosisMatch) {
      return false;
    }

    // 检查排除条件
    if (this.matchesExclusionConditions(rule.exclusionConditions, allDiagnosisCodes, surgeryCodes)) {
      return false;
    }

    // 如果有手术操作要求，检查是否满足
    if (rule.surgeryRanges && rule.surgeryRanges.length > 0) {
      const hasMatchingSurgery = surgeryCodes.some(code =>
        this.matchSurgeryInRanges(code, rule.surgeryRanges)
      );

      if (!hasMatchingSurgery) {
        return false;
      }
    } else {
      // 没有手术操作要求的规则，只需诊断匹配即可
    }

    return true;
  }

  /**
   * 检查诊断是否在范围内
   */
  private matchDiagnosisInRanges(diagnosisCode: string, ranges: IcdRange[]): boolean {
    if (!ranges || ranges.length === 0) {
      return true; // 没有诊断范围限制
    }

    const normalizedCode = this.normalizeIcdCode(diagnosisCode);

    for (const range of ranges) {
      // 规范化范围编码
      const normalizedStart = this.normalizeIcdCode(range.startCode);
      const normalizedEnd = this.normalizeIcdCode(range.endCode);
      if (this.icdCodeInRange(normalizedCode, normalizedStart, normalizedEnd)) {
        return true;
      }
    }

    return false;
  }

  /**
   * 检查手术编码是否在范围内
   */
  private matchSurgeryInRanges(surgeryCode: string, ranges: IcdRange[]): boolean {
    if (!ranges || ranges.length === 0) {
      return true;
    }

    const normalizedCode = this.normalizeSurgeryCode(surgeryCode);

    for (const range of ranges) {
      const normalizedStart = this.normalizeSurgeryCode(range.startCode);
      const normalizedEnd = this.normalizeSurgeryCode(range.endCode);

      if (this.icdCodeInRange(normalizedCode, normalizedStart, normalizedEnd)) {
        return true;
      }
    }

    return false;
  }

  /**
   * 规范化 ICD 编码（用于诊断）
   */
  private normalizeIcdCode(code: string): string {
    // 转大写，移除小数点，保留前4位数字
    const upper = code.toUpperCase();
    const match = upper.match(/^([A-Z]\d{1,4})/);
    if (match) {
      // 移除match后的小数点部分
      return match[1].replace(/\./g, '');
    }
    return upper.replace(/\./g, '');
  }

  /**
   * 规范化手术编码
   */
  private normalizeSurgeryCode(code: string): string {
    // 手术编码通常是数字，补齐3位后比较
    const digits = code.replace(/\D/g, '');
    return digits.padStart(3, '0');
  }

  /**
   * 检查 ICD 编码是否在 start-end 范围内
   */
  private icdCodeInRange(code: string, startCode: string, endCode: string): boolean {
    // 获取字母前缀
    const codeLetter = code.substring(0, 1);
    const startLetter = startCode.substring(0, 1);
    const endLetter = endCode.substring(0, 1);

    // 检查字母是否在范围内
    if (codeLetter < startLetter || codeLetter > endLetter) {
      return false;
    }

    // 提取并清理数字部分（移除小数点）
    const codeNumPart = code.substring(1).replace(/\./g, '');
    const startNumPart = startCode.substring(1).replace(/\./g, '');
    const endNumPart = endCode.substring(1).replace(/\./g, '');

    // 如果范围是单一值（如 I61.0-I61.9）
    if (startNumPart === endNumPart) {
      return codeNumPart.startsWith(startNumPart);
    }

    // 比较数字部分（前4位，位数不足补0）
    const padCode = codeNumPart.padStart(4, '0').substring(0, 4);
    const padStart = startNumPart.padStart(4, '0').substring(0, 4);
    const padEnd = endNumPart.padStart(4, '0').substring(0, 4);

    return padCode >= padStart && padCode <= padEnd;
  }

  /**
   * 检查是否匹配排除条件
   */
  private matchesExclusionConditions(
    exclusionConditions: AdrgRule['exclusionConditions'],
    allDiagnosisCodes: string[],
    surgeryCodes: string[]
  ): boolean {
    if (!exclusionConditions || exclusionConditions.length === 0) {
      return false;
    }

    for (const condition of exclusionConditions) {
      if (this.evaluateCondition(condition, allDiagnosisCodes, surgeryCodes)) {
        return true; // 有匹配排除条件
      }
    }

    return false;
  }

  /**
   * 评估条件
   */
  private evaluateCondition(
    condition: { type: string; code?: string; operator?: string; description?: string },
    allDiagnosisCodes: string[],
    surgeryCodes: string[]
  ): boolean {
    switch (condition.type) {
      case 'diagnosis':
        if (!condition.code) return false;
        return allDiagnosisCodes.some(code => {
          if (condition.operator === 'eq') {
            return code === condition.code;
          }
          return code.includes(condition.code!);
        });

      case 'surgery':
        if (!condition.code) return false;
        return surgeryCodes.some(code => {
          if (condition.operator === 'eq') {
            return code === condition.code;
          }
          return code.includes(condition.code!);
        });

      default:
        return false;
    }
  }

  /**
   * 根据 MDC 和手术编码查找 ADRG
   */
  private findAdrgByMdcAndSurgeries(mdcCode: string, surgeryCodes: string[]): AdrgRule | null {
    const mdcRules = this.rules.filter(r => r.mdcCode === mdcCode);

    if (surgeryCodes.length === 0) {
      // 无手术情况下，返回第一个不需要手术的 ADRG
      return mdcRules.find(r => !r.surgeryRanges || r.surgeryRanges.length === 0) || null;
    }

    for (const rule of mdcRules) {
      if (rule.surgeryRanges && rule.surgeryRanges.length > 0) {
        const hasMatch = surgeryCodes.some(code =>
          this.matchSurgeryInRanges(code, rule.surgeryRanges)
        );
        if (hasMatch) {
          return rule;
        }
      }
    }

    // 如果有手术但没有匹配到需要手术的 ADRG，返回不需要手术的 ADRG
    return mdcRules.find(r => !r.surgeryRanges || r.surgeryRanges.length === 0) || null;
  }

  /**
   * 获取分组结果的详细信息
   */
  getMatchDetails(rule: AdrgRule, mainDiagnosis: IcdCode, surgeries: IcdCode[]): string[] {
    const details: string[] = [];

    details.push(`ADRG: ${rule.adrgCode} - ${rule.adrgName}`);
    details.push(`MDC: ${rule.mdcCode}`);

    // 主诊断匹配
    const diagMatch = this.matchDiagnosisInRanges(mainDiagnosis.code, rule.mainDiagnosisRanges);
    details.push(`主诊断 ${mainDiagnosis.code} (${mainDiagnosis.name}): ${diagMatch ? '✓ 匹配' : '✗ 不匹配'}`);

    // 手术匹配
    if (rule.surgeryRanges && rule.surgeryRanges.length > 0) {
      if (surgeries.length === 0) {
        details.push('手术操作: ✗ 未提供手术');
      } else {
        for (const surgery of surgeries) {
          const surgeryMatch = this.matchSurgeryInRanges(surgery.code, rule.surgeryRanges);
          details.push(`手术 ${surgery.code} (${surgery.name}): ${surgeryMatch ? '✓ 匹配' : '✗ 不匹配'}`);
        }
      }
    } else {
      details.push('手术操作: ○ 该 ADRG 无手术要求');
    }

    return details;
  }

  /**
   * 获取所有规则
   */
  getRules(): AdrgRule[] {
    return this.rules;
  }

  /**
   * 获取某 MDC 下的所有 ADRG
   */
  getAdrgsByMdc(mdcCode: string): AdrgRule[] {
    return this.rules.filter(r => r.mdcCode === mdcCode);
  }
}