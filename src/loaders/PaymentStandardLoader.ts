/**
 * DRG 支付标准加载器
 * 从 CSV/JSON 文件加载 DRG 支付标准数据
 */

import * as fs from 'fs';
import * as path from 'path';
import { PaymentStandard, PaymentAdjustFactor } from '../types';

export class PaymentStandardLoader {
  private standards: PaymentStandard[] = [];
  private dataPath: string;

  constructor(dataPath: string = './data') {
    this.dataPath = dataPath;
  }

  /**
   * 从 CSV 文件加载支付标准
   */
  async loadFromCsv(filePath: string): Promise<PaymentStandard[]> {
    const fullPath = path.resolve(this.dataPath, filePath);
    const content = fs.readFileSync(fullPath, 'utf-8');
    const lines = content.trim().split('\n');

    if (lines.length < 2) {
      throw new Error('CSV 文件格式错误：至少需要标题行和数据行');
    }

    const headers = lines[0].split(',').map(h => h.trim());
    const rawStandards: PaymentStandard[] = [];

    for (let i = 1; i < lines.length; i++) {
      const values = this.parseCSVLine(lines[i]);
      if (values.length < headers.length) continue;

      const standard = this.csvLineToStandard(headers, values);
      if (standard) {
        rawStandards.push(standard);
      }
    }

    // 合并同一 DRG+地市的支付标准（多条 adjustFactors 合并为一条）
    this.standards = this.mergeStandards(rawStandards);
    return this.standards;
  }

  /**
   * 合并同一 DRG+地市的多条记录
   */
  private mergeStandards(rawStandards: PaymentStandard[]): PaymentStandard[] {
    const mergedMap = new Map<string, PaymentStandard>();

    for (const standard of rawStandards) {
      const key = `${standard.drgCode}_${standard.cityCode}`;
      const existing = mergedMap.get(key);

      if (existing) {
        // 合并调整因素
        if (standard.adjustFactors && standard.adjustFactors.length > 0) {
          if (!existing.adjustFactors) {
            existing.adjustFactors = [];
          }
          for (const factor of standard.adjustFactors) {
            // 避免重复添加相同类型的调整因素
            const exists = existing.adjustFactors!.some(
              ef => ef.factorType === factor.factorType &&
                    ef.factorValue === factor.factorValue
            );
            if (!exists) {
              existing.adjustFactors.push(factor);
            }
          }
        }
      } else {
        mergedMap.set(key, { ...standard });
      }
    }

    return Array.from(mergedMap.values());
  }

  /**
   * 从 JSON 文件加载支付标准
   */
  async loadFromJson(filePath: string): Promise<PaymentStandard[]> {
    const fullPath = path.resolve(this.dataPath, filePath);
    const content = fs.readFileSync(fullPath, 'utf-8');
    const data = JSON.parse(content);

    if (Array.isArray(data)) {
      this.standards = data;
    } else if (data.standards && Array.isArray(data.standards)) {
      this.standards = data.standards;
    } else if (data.paymentStandards && Array.isArray(data.paymentStandards)) {
      this.standards = data.paymentStandards;
    } else {
      throw new Error('JSON 文件格式错误：需要包含 standards 或 paymentStandards 数组');
    }

    return this.standards;
  }

  /**
   * 验证支付标准数据
   */
  validate(): { valid: boolean; errors: string[] } {
    const errors: string[] = [];

    for (let i = 0; i < this.standards.length; i++) {
      const standard = this.standards[i];

      if (!standard.drgCode) {
        errors.push(`支付标准 ${i + 1}: 缺少 DRG 编码`);
      }
      if (!standard.cityCode) {
        errors.push(`支付标准 ${i + 1}: 缺少地市编码`);
      }
      if (typeof standard.basePayment !== 'number' || standard.basePayment < 0) {
        errors.push(`支付标准 ${i + 1}: 基础支付金额无效（需为非负数字）`);
      }

      // 验证调整因素
      if (standard.adjustFactors) {
        for (const factor of standard.adjustFactors) {
          if (!factor.factorType) {
            errors.push(`支付标准 ${i + 1}: 调整因素缺少类型`);
          }
          if (typeof factor.adjustRate !== 'number') {
            errors.push(`支付标准 ${i + 1}: 调整因素的调整比率无效`);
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
   * 获取所有支付标准
   */
  getStandards(): PaymentStandard[] {
    return this.standards;
  }

  /**
   * 根据地市编码获取支付标准
   */
  getStandardsByCity(cityCode: string): PaymentStandard[] {
    return this.standards.filter(s => s.cityCode === cityCode);
  }

  /**
   * 根据 DRG 编码和地市获取支付标准
   */
  getStandard(drgCode: string, cityCode: string): PaymentStandard | undefined {
    return this.standards.find(s => s.drgCode === drgCode && s.cityCode === cityCode);
  }

  /**
   * 获取 DRG 支付金额
   */
  getPayment(drgCode: string, cityCode: string, patientAge?: number, patientGender?: string): number | undefined {
    const standard = this.getStandard(drgCode, cityCode);
    if (!standard) {
      return undefined;
    }

    let payment = standard.basePayment;

    // 应用调整因素
    if (standard.adjustFactors && standard.adjustFactors.length > 0) {
      for (const factor of standard.adjustFactors) {
        let applyFactor = false;

        switch (factor.factorType) {
          case 'age':
            if (patientAge !== undefined) {
              const factorStr = factor.factorValue.toString();
              const ageThreshold = parseFloat(factorStr.replace(/[^0-9.]/g, ''));
              if (factorStr.startsWith('>')) {
                applyFactor = patientAge > ageThreshold;
              } else if (factorStr.startsWith('<')) {
                applyFactor = patientAge < ageThreshold;
              } else {
                applyFactor = patientAge >= ageThreshold;
              }
            }
            break;

          case 'gender':
            if (patientGender && factor.factorValue) {
              applyFactor = patientGender.toUpperCase() === (factor.factorValue as string).toUpperCase();
            }
            break;

          case 'complexity':
            // complexity 由其他模块计算后传入
            applyFactor = true;
            break;

          case 'days':
            // 住院天数调整，由调用方处理
            applyFactor = true;
            break;
        }

        if (applyFactor) {
          // 调整比率：正数加收，负数减收
          payment = payment * (1 + factor.adjustRate);
        }
      }
    }

    return Math.round(payment * 100) / 100;
  }

  /**
   * 获取所有支持的地市
   */
  getSupportedCities(): { cityCode: string; cityName: string }[] {
    const cityMap = new Map<string, string>();
    for (const standard of this.standards) {
      cityMap.set(standard.cityCode, standard.cityName);
    }
    return Array.from(cityMap.entries()).map(([cityCode, cityName]) => ({ cityCode, cityName }));
  }

  /**
   * 获取 DRG 编码列表
   */
  getDrgCodes(): string[] {
    const drgSet = new Set<string>();
    for (const standard of this.standards) {
      drgSet.add(standard.drgCode);
    }
    return Array.from(drgSet);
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
   * 将 CSV 行转换为支付标准对象
   */
  private csvLineToStandard(headers: string[], values: string[]): PaymentStandard | null {
    try {
      const row: { [key: string]: string } = {};
      headers.forEach((header, index) => {
        row[header] = values[index] || '';
      });

      // 解析调整因素
      const adjustFactors: PaymentAdjustFactor[] = [];
      if (row['adjustFactors']) {
        const factors = row['adjustFactors'].split(';');
        for (const factor of factors) {
          const parts = factor.split(':');
          if (parts.length >= 3) {
            adjustFactors.push({
              factorType: parts[0].trim() as 'age' | 'gender' | 'complexity' | 'days',
              factorValue: parts[1].trim(),
              adjustRate: parseFloat(parts[2].trim()) || 0
            });
          }
        }
      }

      return {
        drgCode: row['drgCode'] || row['DRG编码'] || '',
        cityCode: row['cityCode'] || row['地市编码'] || '',
        cityName: row['cityName'] || row['地市名称'] || '',
        basePayment: parseFloat(row['basePayment'] || row['基础支付'] || '0'),
        adjustFactors: adjustFactors.length > 0 ? adjustFactors : undefined
      };
    } catch (error) {
      console.error('CSV 行解析失败:', error);
      return null;
    }
  }
}
