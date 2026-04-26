/**
 * ADRG 规则表加载器
 * 从 CSV/JSON 文件加载 ADRG 规则数据
 */

import * as fs from 'fs';
import * as path from 'path';
import { AdrgRule, IcdRange, RuleCondition } from '../types';

export class AdrgRuleLoader {
  private rules: AdrgRule[] = [];
  private dataPath: string;

  constructor(dataPath: string = './data') {
    this.dataPath = dataPath;
  }

  /**
   * 从 CSV 文件加载规则
   */
  async loadFromCsv(filePath: string): Promise<AdrgRule[]> {
    const fullPath = path.resolve(this.dataPath, filePath);
    const content = fs.readFileSync(fullPath, 'utf-8');
    const lines = content.trim().split('\n');

    if (lines.length < 2) {
      throw new Error('CSV 文件格式错误：至少需要标题行和数据行');
    }

    const headers = lines[0].split(',').map(h => h.trim());
    const rules: AdrgRule[] = [];

    for (let i = 1; i < lines.length; i++) {
      const values = this.parseCSVLine(lines[i]);
      if (values.length < headers.length) continue;

      const rule = this.csvLineToRule(headers, values);
      if (rule) {
        rules.push(rule);
      }
    }

    this.rules = rules;
    return rules;
  }

  /**
   * 从 JSON 文件加载规则
   */
  async loadFromJson(filePath: string): Promise<AdrgRule[]> {
    const fullPath = path.resolve(this.dataPath, filePath);
    const content = fs.readFileSync(fullPath, 'utf-8');
    const data = JSON.parse(content);

    if (Array.isArray(data)) {
      this.rules = data;
    } else if (data.rules && Array.isArray(data.rules)) {
      this.rules = data.rules;
    } else {
      throw new Error('JSON 文件格式错误：需要包含 rules 数组');
    }

    return this.rules;
  }

  /**
   * 验证规则表
   */
  validate(): { valid: boolean; errors: string[] } {
    const errors: string[] = [];

    for (let i = 0; i < this.rules.length; i++) {
      const rule = this.rules[i];

      if (!rule.adrgCode) {
        errors.push(`规则 ${i + 1}: 缺少 ADRG 编码`);
      }
      if (!rule.adrgName) {
        errors.push(`规则 ${i + 1}: 缺少 ADRG 名称`);
      }
      if (!rule.mdcCode) {
        errors.push(`规则 ${i + 1}: 缺少 MDC 编码`);
      }
      if (!rule.mainDiagnosisRanges || rule.mainDiagnosisRanges.length === 0) {
        errors.push(`规则 ${i + 1}: 缺少主要诊断条件`);
      }

      // 验证诊断范围
      if (rule.mainDiagnosisRanges) {
        for (const range of rule.mainDiagnosisRanges) {
          if (!range.startCode || !range.endCode) {
            errors.push(`规则 ${i + 1}: 诊断范围缺少起始或结束编码`);
          }
        }
      }
    }

    return {
      valid: errors.length === 0,
      errors
    };
  }

  /**
   * 获取所有规则
   */
  getRules(): AdrgRule[] {
    return this.rules;
  }

  /**
   * 根据 MDC 代码获取规则
   */
  getRulesByMdc(mdcCode: string): AdrgRule[] {
    return this.rules.filter(r => r.mdcCode === mdcCode);
  }

  /**
   * 根据 ADRG 代码获取规则
   */
  getRuleByAdrg(adrgCode: string): AdrgRule | undefined {
    return this.rules.find(r => r.adrgCode === adrgCode);
  }

  /**
   * 根据诊断编码查询匹配的 ADRG
   */
  findMatchingAdrg(mainDiagnosisCode: string, surgeryCodes: string[] = []): AdrgRule[] {
    const matches: AdrgRule[] = [];

    for (const rule of this.rules) {
      if (this.matchesRule(rule, mainDiagnosisCode, surgeryCodes)) {
        matches.push(rule);
      }
    }

    return matches;
  }

  /**
   * 检查是否匹配规则
   */
  private matchesRule(rule: AdrgRule, diagnosisCode: string, surgeryCodes: string[]): boolean {
    // 检查主诊断是否在范围内
    let diagnosisMatch = false;
    for (const range of rule.mainDiagnosisRanges) {
      if (this.icdInRange(diagnosisCode, range)) {
        diagnosisMatch = true;
        break;
      }
    }

    if (!diagnosisMatch) {
      return false;
    }

    // 如果有手术操作要求，检查是否满足
    if (rule.surgeryRanges && rule.surgeryRanges.length > 0) {
      const hasMatchingSurgery = surgeryCodes.some(surgeryCode => {
        return rule.surgeryRanges!.some(range => this.icdInRange(surgeryCode, range));
      });

      if (!hasMatchingSurgery) {
        return false;
      }
    }

    // 检查排除条件
    for (const exclusion of rule.exclusionConditions || []) {
      if (this.evaluateCondition(exclusion, diagnosisCode, surgeryCodes)) {
        return false;
      }
    }

    return true;
  }

  /**
   * 检查 ICD 编码是否在范围内
   */
  private icdInRange(code: string, range: IcdRange): boolean {
    // 获取 ICD 编码的主干部分（前3位字母+数字，用于主要诊断大类比较）
    const getMainPart = (icd: string): string => {
      // 提取字母前缀和数字部分
      const match = icd.match(/^([A-Z]+)(\d+)/i);
      if (match) {
        return match[1].toUpperCase() + match[2].padStart(4, '0');
      }
      return icd.toUpperCase().replace(/\./g, '').padEnd(8, '0');
    };

    const normalizedCode = getMainPart(code);
    const normalizedStart = getMainPart(range.startCode);
    const normalizedEnd = getMainPart(range.endCode);

    // 如果起始和结束相同，直接比较主干
    if (normalizedStart === normalizedEnd) {
      return normalizedCode === normalizedStart;
    }

    // 检查是否在范围内
    return normalizedCode >= normalizedStart && normalizedCode <= normalizedEnd;
  }

  /**
   * 评估条件
   */
  private evaluateCondition(condition: RuleCondition, diagnosisCode: string, surgeryCodes: string[]): boolean {
    switch (condition.type) {
      case 'diagnosis':
        return condition.operator === 'eq'
          ? diagnosisCode === condition.code
          : diagnosisCode.includes(condition.code as string);

      case 'surgery':
        return surgeryCodes.some(code =>
          condition.operator === 'eq' ? code === condition.code : code.includes(condition.code as string)
        );

      case 'age':
        // 需要患者年龄，这里简化处理
        return false;

      case 'gender':
        // 需要患者性别，这里简化处理
        return false;

      default:
        return false;
    }
  }

  /**
   * 解析 CSV 行（处理引号内的逗号）
   */
  private parseCSVLine(line: string): string[] {
    const result: string[] = [];
    let current = '';
    let inQuotes = false;

    for (let i = 0; i < line.length; i++) {
      const char = line[i];

      if (char === '"') {
        inQuotes = !inQuotes;
      } else if (char === ',' && !inQuotes) {
        result.push(current.trim());
        current = '';
      } else {
        current += char;
      }
    }

    result.push(current.trim());
    return result;
  }

  /**
   * 将 CSV 行转换为规则对象
   */
  private csvLineToRule(headers: string[], values: string[]): AdrgRule | null {
    try {
      const row: { [key: string]: string } = {};
      headers.forEach((header, index) => {
        row[header] = values[index] || '';
      });

      // 解析 ICD 范围
      const mainDiagnosisRanges: IcdRange[] = [];
      if (row['mainDiagnosisRanges']) {
        const ranges = row['mainDiagnosisRanges'].split(';');
        for (const range of ranges) {
          const parts = range.split('-');
          if (parts.length === 2) {
            mainDiagnosisRanges.push({
              startCode: parts[0].trim(),
              endCode: parts[1].trim(),
              description: parts[2]?.trim()
            });
          }
        }
      }

      // 解析手术操作范围
      const surgeryRanges: IcdRange[] = [];
      if (row['surgeryRanges']) {
        const ranges = row['surgeryRanges'].split(';');
        for (const range of ranges) {
          const parts = range.split('-');
          if (parts.length >= 2) {
            surgeryRanges.push({
              startCode: parts[0].trim(),
              endCode: parts[1].trim(),
              description: parts[2]?.trim()
            });
          }
        }
      }

      // 解析其他条件
      const otherConditions: RuleCondition[] = [];
      if (row['otherConditions']) {
        const conditions = row['otherConditions'].split(';');
        for (const cond of conditions) {
          const parts = cond.split(':');
          if (parts.length >= 2) {
            otherConditions.push({
              type: parts[0].trim() as 'diagnosis' | 'surgery' | 'age' | 'gender' | 'other',
              description: parts[1].trim()
            });
          }
        }
      }

      // 解析排除条件
      const exclusionConditions: RuleCondition[] = [];
      if (row['exclusionConditions']) {
        const conditions = row['exclusionConditions'].split(';');
        for (const cond of conditions) {
          const parts = cond.split(':');
          if (parts.length >= 2) {
            exclusionConditions.push({
              type: parts[0].trim() as 'diagnosis' | 'surgery' | 'age' | 'gender' | 'other',
              description: parts[1].trim()
            });
          }
        }
      }

      return {
        adrgCode: row['adrgCode'] || row['ADRG编码'] || '',
        adrgName: row['adrgName'] || row['ADRG名称'] || '',
        mdcCode: row['mdcCode'] || row['MDC编码'] || '',
        mainDiagnosisRanges,
        surgeryRanges,
        otherConditions,
        exclusionConditions
      };
    } catch (error) {
      console.error('CSV 行解析失败:', error);
      return null;
    }
  }
}