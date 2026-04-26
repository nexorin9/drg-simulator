/**
 * 主要诊断 MDC 分类器
 * 根据 ICD-10 主诊断编码判定患者属于哪个 MDC（主要诊断大类）
 */

import { MDC, IcdCode } from '../types';

interface MdcRange {
  startCode: string;  // ICD-10 起始编码
  endCode: string;    // ICD-10 结束编码
  mdcCode: string;    // MDC 编码
}

export class MdcClassifier {
  private mdcMap: Map<string, MDC> = new Map();
  private icdToMdcRanges: MdcRange[] = [];

  constructor() {
    this.initializeMdcMap();
    this.initializeIcdToMdcRanges();
  }

  /**
   * 初始化 MDC 映射表
   */
  private initializeMdcMap(): void {
    const mdcs: MDC[] = [
      { code: 'MDCA', name: '神经系统疾病及功能障碍' },
      { code: 'MDCB', name: '心血管系统疾病及功能障碍' },
      { code: 'MDCC', name: '呼吸系统疾病及功能障碍' },
      { code: 'MDCD', name: '消化系统疾病及功能障碍' },
      { code: 'MDCE', name: '肝胆系统疾病及功能障碍' },
      { code: 'MDCF', name: '肌肉骨骼系统疾病及功能障碍' },
      { code: 'MDCG', name: '生殖系统疾病及功能障碍' },
      { code: 'MDCH', name: '妊娠、分娩及产褥期' },
      { code: 'MDCI', name: '新生儿及围产期疾病' },
      { code: 'MDCJ', name: '耳、眼疾病及功能障碍' },
      { code: 'MDCK', name: '内分泌、营养及代谢疾病' },
      { code: 'MDCL', name: '皮肤系统疾病及功能障碍' },
      { code: 'MDCM', name: '血液系统疾病及功能障碍' },
      { code: 'MDCN', name: '酒精/药物使用及依赖' },
      { code: 'MDCO', name: '烧伤' },
      { code: 'MDCP', name: '感染性疾病' },
      { code: 'MDCR', name: '精神疾病及障碍' },
      { code: 'MDCS', name: '创伤及中毒' },
      { code: 'MDCT', name: '骨病及异常（先天）' },
      { code: 'MDCU', name: '酒精/药物使用导致的精神障碍' },
      { code: 'MDCV', name: '多发严重创伤' },
      { code: 'MDCW', name: '继发性诊断' },
      { code: 'MDCX', name: '因精神原因就医' },
      { code: 'MDCY', name: 'HIV 感染' },
      { code: 'MDCZ', name: '多重分类' },
    ];

    mdcs.forEach(mdc => this.mdcMap.set(mdc.code, mdc));
  }

  /**
   * 初始化 ICD-10 到 MDC 的映射范围
   * 基于国家医保局 DRG 分组规则
   */
  private initializeIcdToMdcRanges(): void {
    // 预先分组（优先级最高）
    this.icdToMdcRanges.push(
      // 器官移植
      { startCode: 'A01', endCode: 'A02', mdcCode: 'MDCP' },
      // HIV
      { startCode: 'B20', endCode: 'B24', mdcCode: 'MDCY' },
    );

    // MDCA - 神经系统疾病及功能障碍 (A00-B99 传染病, G00-G98 神经系统, I60-I69 脑血管)
    this.icdToMdcRanges.push(
      { startCode: 'A00', endCode: 'B99', mdcCode: 'MDCA' },
      { startCode: 'G00', endCode: 'G98', mdcCode: 'MDCA' },
      { startCode: 'I60', endCode: 'I69', mdcCode: 'MDCA' },
    );

    // MDCB - 心血管系统疾病及功能障碍 (I00-I99)
    this.icdToMdcRanges.push(
      { startCode: 'I00', endCode: 'I99', mdcCode: 'MDCB' },
    );

    // MDCC - 呼吸系统疾病及功能障碍 (J00-J99)
    this.icdToMdcRanges.push(
      { startCode: 'J00', endCode: 'J99', mdcCode: 'MDCC' },
    );

    // MDCD - 消化系统疾病及功能障碍 (K00-K67, K92-K93)
    this.icdToMdcRanges.push(
      { startCode: 'K00', endCode: 'K67', mdcCode: 'MDCD' },
      { startCode: 'K92', endCode: 'K93', mdcCode: 'MDCD' },
    );

    // MDCE - 肝胆系统疾病及功能障碍 (K68-K91)
    this.icdToMdcRanges.push(
      { startCode: 'K68', endCode: 'K91', mdcCode: 'MDCE' },
    );

    // MDCF - 肌肉骨骼系统疾病及功能障碍 (M00-M99)
    this.icdToMdcRanges.push(
      { startCode: 'M00', endCode: 'M99', mdcCode: 'MDCF' },
    );

    // MDCG - 生殖系统疾病及功能障碍 (N00-N99)
    this.icdToMdcRanges.push(
      { startCode: 'N00', endCode: 'N99', mdcCode: 'MDCG' },
    );

    // MDCH - 妊娠、分娩及产褥期 (O00-O99)
    this.icdToMdcRanges.push(
      { startCode: 'O00', endCode: 'O99', mdcCode: 'MDCH' },
    );

    // MDCI - 新生儿及围产期疾病 (P00-P96)
    this.icdToMdcRanges.push(
      { startCode: 'P00', endCode: 'P96', mdcCode: 'MDCI' },
    );

    // MDCJ - 耳、眼疾病及功能障碍 (H00-H95)
    this.icdToMdcRanges.push(
      { startCode: 'H00', endCode: 'H95', mdcCode: 'MDCJ' },
    );

    // MDCK - 内分泌、营养及代谢疾病 (E00-E90)
    this.icdToMdcRanges.push(
      { startCode: 'E00', endCode: 'E90', mdcCode: 'MDCK' },
    );

    // MDCL - 皮肤系统疾病及功能障碍 (L00-L99)
    this.icdToMdcRanges.push(
      { startCode: 'L00', endCode: 'L99', mdcCode: 'MDCL' },
    );

    // MDCM - 血液系统疾病及功能障碍 (D50-D89)
    this.icdToMdcRanges.push(
      { startCode: 'D50', endCode: 'D89', mdcCode: 'MDCM' },
    );

    // MDCN - 酒精/药物使用及依赖 (F10-F19, F50-F99)
    this.icdToMdcRanges.push(
      { startCode: 'F10', endCode: 'F19', mdcCode: 'MDCN' },
      { startCode: 'F50', endCode: 'F99', mdcCode: 'MDCN' },
    );

    // MDCO - 烧伤 (T30-T32)
    this.icdToMdcRanges.push(
      { startCode: 'T30', endCode: 'T32', mdcCode: 'MDCO' },
    );

    // MDCR - 精神疾病及障碍 (F00-F09, F20-F49)
    this.icdToMdcRanges.push(
      { startCode: 'F00', endCode: 'F09', mdcCode: 'MDCR' },
      { startCode: 'F20', endCode: 'F49', mdcCode: 'MDCR' },
    );

    // MDCS - 创伤及中毒 (S00-T35, T66-T98, V00-Y98)
    this.icdToMdcRanges.push(
      { startCode: 'S00', endCode: 'T35', mdcCode: 'MDCS' },
      { startCode: 'T66', endCode: 'T98', mdcCode: 'MDCS' },
      { startCode: 'V00', endCode: 'Y98', mdcCode: 'MDCS' },
    );

    // MDCT - 骨病及异常（先天）(Q00-Q99)
    this.icdToMdcRanges.push(
      { startCode: 'Q00', endCode: 'Q99', mdcCode: 'MDCT' },
    );

    // MDCW - 继发性诊断 (Z00-Z99)
    this.icdToMdcRanges.push(
      { startCode: 'Z00', endCode: 'Z99', mdcCode: 'MDCW' },
    );

    // MDCZ - 多重分类 (U00-U99)
    this.icdToMdcRanges.push(
      { startCode: 'U00', endCode: 'U99', mdcCode: 'MDCZ' },
    );

    // 肿瘤 (C00-D49) - 归入 MDCA
    this.icdToMdcRanges.push(
      { startCode: 'C00', endCode: 'D49', mdcCode: 'MDCA' },
    );
  }

  /**
   * 分类 ICD 编码到 MDC
   */
  classify(icdCode: string | IcdCode): MDC | null {
    const code = typeof icdCode === 'string' ? icdCode : icdCode.code;

    // 首先验证编码格式是否有效
    if (!this.isValidIcdCode(code)) {
      return null;
    }

    // 规范化编码（转大写，只移除小数点后的部分）
    const normalizedCode = this.normalizeIcdCode(code);

    // 查找匹配的 MDC
    for (const range of this.icdToMdcRanges) {
      if (this.isCodeInRange(normalizedCode, range.startCode, range.endCode)) {
        return this.mdcMap.get(range.mdcCode) || null;
      }
    }

    return null;
  }

  /**
   * 根据 ICD 编码获取 MDC 代码
   */
  getMdcCode(icdCode: string | IcdCode): string | null {
    const mdc = this.classify(icdCode);
    return mdc ? mdc.code : null;
  }

  /**
   * 获取所有 MDC 列表
   */
  getAllMdcs(): MDC[] {
    return Array.from(this.mdcMap.values());
  }

  /**
   * 检查 ICD 编码是否有效
   */
  isValidIcdCode(icdCode: string): boolean {
    // ICD-10 格式: 字母 + 2位数字 + (可选 . + 1-4位数字)
    const pattern = /^[A-Z]\d{2}(\.\d{1,4})?$/i;
    return pattern.test(icdCode.trim());
  }

  /**
   * 规范化 ICD 编码 - 只保留字母和主要数字部分
   * I61.0 -> I61, I610 -> I61, I10 -> I10
   */
  private normalizeIcdCode(code: string): string {
    // 转大写
    const upper = code.toUpperCase();
    // 提取字母 + 数字部分（最多4位）
    const match = upper.match(/^([A-Z]\d{1,4})/);
    return match ? match[1] : upper;
  }

  /**
   * 提取 ICD 编码的数字部分
   */
  private extractNumericPart(code: string): number {
    const match = code.match(/^[A-Z](\d+)/i);
    return match ? parseInt(match[1], 10) : 0;
  }

  /**
   * 检查编码是否在范围内
   */
  private isCodeInRange(code: string, startCode: string, endCode: string): boolean {
    // 首先比较字母前缀
    const codeLetter = code.substring(0, 1);
    const startLetter = startCode.substring(0, 1);
    const endLetter = endCode.substring(0, 1);

    // 检查字母是否在范围内
    if (codeLetter < startLetter || codeLetter > endLetter) {
      return false;
    }

    // 如果字母相同，进一步比较数字部分
    if (codeLetter === startLetter && codeLetter === endLetter) {
      const codeNum = this.extractNumericPart(code);
      const startNum = this.extractNumericPart(startCode);
      const endNum = this.extractNumericPart(endCode);

      return codeNum >= startNum && codeNum <= endNum;
    }

    // 跨字母范围时，只要字母在范围内即可
    return true;
  }
}