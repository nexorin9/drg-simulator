/**
 * 先期分组判断器
 * 处理「先期分组」逻辑
 * 根据重要手术操作（通常为 CC/MCC 条件）或并发重要合并症，将病例分入特定先期分组
 */

import { MDC, IcdCode } from '../types';

export interface PreMdcRule {
  preMdcCode: string;       // 先期分组代码，如 "00A"
  preMdcName: string;       // 先期分组名称，如 "器官移植"
  description: string;     // 描述
  // 触发条件：手术操作编码范围
  surgeryRanges: { startCode: string; endCode: string }[];
  // 触发条件：诊断编码范围
  diagnosisRanges: { startCode: string; endCode: string }[];
}

export class PreMdcClassifier {
  private preMdcRules: PreMdcRule[] = [];
  private mdcMap: Map<string, MDC> = new Map();

  constructor() {
    this.initializePreMdcRules();
    this.initializeMdcMap();
  }

  /**
   * 初始化先期分组规则表
   * 基于国家医保局 DRG 分组方案中的先期分组规则
   */
  private initializePreMdcRules(): void {
    this.preMdcRules = [
      {
        preMdcCode: '00A',
        preMdcName: '器官移植',
        description: '器官移植或骨髓移植',
        surgeryRanges: [
          { startCode: '30.0', endCode: '30.4' },  // 心脏移植
          { startCode: '31.1', endCode: '31.9' },  // 肺移植
          { startCode: '41.0', endCode: '41.9' },  // 骨髓移植
          { startCode: '50.5', endCode: '50.6' },  // 肝移植
          { startCode: '52.5', endCode: '52.6' },  // 胰腺移植
          { startCode: '55.5', endCode: '55.6' },  // 肾移植
          { startCode: '33.5', endCode: '33.6' },  // 心肺联合移植
        ],
        diagnosisRanges: [
          { startCode: 'T86.0', endCode: 'T86.9' }, // 移植器官排斥
        ],
      },
      {
        preMdcCode: '00B',
        preMdcName: '骨髓移植',
        description: '骨髓移植/造血干细胞移植',
        surgeryRanges: [
          { startCode: '41.0', endCode: '41.1' },  // 骨髓采集和移植
          { startCode: '99.0', endCode: '99.2' },   // 造血干细胞相关操作
        ],
        diagnosisRanges: [
          { startCode: 'Z94.8', endCode: 'Z94.8' }, // 骨髓移植状态
        ],
      },
      {
        preMdcCode: '00C',
        preMdcName: '先天性心脏病手术',
        description: '先天性心脏病手术',
        surgeryRanges: [
          { startCode: '35.0', endCode: '35.3' },  // 心脏瓣膜手术
          { startCode: '35.5', endCode: '35.6' },   // 先天性心脏病手术
          { startCode: '35.7', endCode: '35.8' },   // 心包和心脏肿瘤手术
          { startCode: '36.0', endCode: '36.3' },   // 冠状动脉手术
        ],
        diagnosisRanges: [
          { startCode: 'Q20.0', endCode: 'Q28.9' }, // 先天性心脏病
        ],
      },
      {
        preMdcCode: '00D',
        preMdcName: '心脏手术',
        description: '心脏直视手术',
        surgeryRanges: [
          { startCode: '35.0', endCode: '35.9' },  // 心脏手术
          { startCode: '36.0', endCode: '36.9' },   // 冠状动脉手术
          { startCode: '37.0', endCode: '37.9' },   // 其他心脏手术
        ],
        diagnosisRanges: [],
      },
      {
        preMdcCode: '00E',
        preMdcName: '主动脉手术',
        description: '主动脉手术',
        surgeryRanges: [
          { startCode: '38.0', endCode: '38.2' },  // 血管手术
          { startCode: '38.4', endCode: '38.6' },   // 主动脉手术
        ],
        diagnosisRanges: [
          { startCode: 'I71.0', endCode: 'I71.9' }, // 主动脉瘤和主动脉夹层
        ],
      },
      {
        preMdcCode: '00F',
        preMdcName: '脑血管手术',
        description: '颅内血管手术',
        surgeryRanges: [
          { startCode: '38.3', endCode: '38.3' },  // 颅内血管手术
          { startCode: '39.5', endCode: '39.5' },   // 颅内血管手术
        ],
        diagnosisRanges: [
          { startCode: 'I60.0', endCode: 'I69.9' }, // 脑血管病
        ],
      },
      {
        preMdcCode: '00G',
        preMdcName: '胰腺手术/肝移植',
        description: '胰腺和肝胆系统手术',
        surgeryRanges: [
          { startCode: '52.5', endCode: '52.7' },  // 胰腺手术
          { startCode: '50.5', endCode: '50.6' },  // 肝移植
          { startCode: '51.0', endCode: '51.9' },  // 胆道手术
        ],
        diagnosisRanges: [
          { startCode: 'K85.0', endCode: 'K85.9' }, // 急性胰腺炎
          { startCode: 'K70.0', endCode: 'K77.9' }, // 肝病
        ],
      },
      {
        preMdcCode: '00H',
        preMdcName: '肾手术',
        description: '肾和尿路手术',
        surgeryRanges: [
          { startCode: '55.0', endCode: '55.9' },  // 肾手术
          { startCode: '56.0', endCode: '56.9' },  // 输尿管手术
        ],
        diagnosisRanges: [
          { startCode: 'N17.0', endCode: 'N19.9' }, // 急性肾衰竭
        ],
      },
      {
        preMdcCode: '00I',
        preMdcName: '血液净化',
        description: '血液透析和腹膜透析',
        surgeryRanges: [
          { startCode: '38.9', endCode: '38.9' },  // 静脉切开和插管（透析用）
          { startCode: '54.9', endCode: '54.9' },  // 腹膜透析相关
        ],
        diagnosisRanges: [
          { startCode: 'Z49.0', endCode: 'Z49.9' }, // 透析状态
        ],
      },
      {
        preMdcCode: '00J',
        preMdcName: '新生儿手术',
        description: '新生儿期手术',
        surgeryRanges: [
          { startCode: '31.1', endCode: '31.9' },  // 喉和气管手术（新生儿）
          { startCode: '38.0', endCode: '38.9' },  // 血管手术（新生儿）
          { startCode: '45.0', endCode: '45.9' },  // 肠道手术（新生儿）
        ],
        diagnosisRanges: [
          { startCode: 'P00.0', endCode: 'P96.9' }, // 新生儿特发于围产期的疾病
        ],
      },
      {
        preMdcCode: '00K',
        preMdcName: '感染性疾病手术',
        description: '传染病相关手术',
        surgeryRanges: [
          { startCode: '01.0', endCode: '01.9' },  // 颅脑手术（感染）
          { startCode: '30.1', endCode: '30.9' },  // 肺切除术（感染）
        ],
        diagnosisRanges: [
          { startCode: 'A00.0', endCode: 'B99.9' }, // 传染病
        ],
      },
      {
        preMdcCode: '00L',
        preMdcName: '多发严重创伤',
        description: '多部位严重创伤',
        surgeryRanges: [
          { startCode: '00.0', endCode: '00.9' },  // 联合手术
        ],
        diagnosisRanges: [
          { startCode: 'T01.0', endCode: 'T01.9' }, // 累及身体多部位的开放性创伤
          { startCode: 'T05.0', endCode: 'T05.9' }, // 创伤性截肢（累及多肢体）
          { startCode: 'T07.0', endCode: 'T07.9' }, // 多处损伤
        ],
      },
      {
        preMdcCode: '00M',
        preMdcName: '呼吸机辅助呼吸',
        description: '呼吸机辅助呼吸（>=96小时）',
        surgeryRanges: [
          { startCode: '96.7', endCode: '96.7' },   // 呼吸机辅助呼吸
        ],
        diagnosisRanges: [
          { startCode: 'J96.0', endCode: 'J96.9' }, // 呼吸衰竭
        ],
      },
      {
        preMdcCode: '00N',
        preMdcName: 'ECMO',
        description: '体外膜氧合（ECMO）',
        surgeryRanges: [
          { startCode: '37.6', endCode: '37.6' },   // ECMO
          { startCode: '39.6', endCode: '39.6' },   // 体外循环
        ],
        diagnosisRanges: [],
      },
    ];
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
   * 检查是否匹配先期分组
   * @param surgeries 手术操作列表
   * @param diagnoses 诊断列表（包含主诊断和其他诊断）
   * @returns 匹配的先期分组，如果没有匹配则返回 null
   */
  classify(surgeries: IcdCode[], diagnoses: IcdCode[]): PreMdcRule | null {
    // 检查手术操作是否匹配先期分组规则
    for (const surgery of surgeries) {
      for (const rule of this.preMdcRules) {
        if (this.isSurgeryInRule(surgery.code, rule)) {
          return rule;
        }
      }
    }

    // 检查诊断是否匹配先期分组规则
    for (const diagnosis of diagnoses) {
      for (const rule of this.preMdcRules) {
        if (this.isDiagnosisInRule(diagnosis.code, rule)) {
          return rule;
        }
      }
    }

    return null;
  }

  /**
   * 检查手术操作是否在规则范围内
   */
  private isSurgeryInRule(surgeryCode: string, rule: PreMdcRule): boolean {
    const normalizedCode = this.normalizeSurgeryCode(surgeryCode);

    for (const range of rule.surgeryRanges) {
      const normalizedStart = this.normalizeSurgeryCode(range.startCode);
      const normalizedEnd = this.normalizeSurgeryCode(range.endCode);

      if (this.isCodeInRange(normalizedCode, normalizedStart, normalizedEnd)) {
        return true;
      }
    }

    return false;
  }

  /**
   * 检查诊断是否在规则范围内
   */
  private isDiagnosisInRule(diagnosisCode: string, rule: PreMdcRule): boolean {
    const normalizedCode = this.normalizeDiagnosisCode(diagnosisCode);

    for (const range of rule.diagnosisRanges) {
      const normalizedStart = this.normalizeDiagnosisCode(range.startCode);
      const normalizedEnd = this.normalizeDiagnosisCode(range.endCode);

      if (this.isCodeInRange(normalizedCode, normalizedStart, normalizedEnd)) {
        return true;
      }
    }

    return false;
  }

  /**
   * 规范化手术操作编码（ICD-9-CM-3）
   * 格式: 2位数字 + (可选 . + 1-2位数字) -> 统一为3位数字
   * 例如: 35.2 -> 352, 01.0 -> 010, 3.9 -> 039
   */
  private normalizeSurgeryCode(code: string): string {
    const upper = code.toUpperCase().trim();
    // 移除小数点
    const withoutDot = upper.replace(/\./g, '');

    // 如果不足3位，补齐为3位（不足三位前面补0）
    // 如果超过3位，截取前3位（因为ICD-9-CM-3手术编码通常是2-3位）
    if (withoutDot.length < 3) {
      return withoutDot.padStart(3, '0');
    }
    return withoutDot.substring(0, 3);
  }

  /**
   * 规范化诊断编码（ICD-10）
   */
  private normalizeDiagnosisCode(code: string): string {
    const upper = code.toUpperCase().trim();
    // 提取字母 + 数字部分（最多4位）
    const match = upper.match(/^([A-Z]\d{1,4})/);
    return match ? match[1] : upper;
  }

  /**
   * 检查编码是否在范围内（数值比较）
   */
  private isCodeInRange(code: string, startCode: string, endCode: string): boolean {
    // 提取字母前缀和数字部分
    const codeLetter = code.substring(0, 1);
    const startLetter = startCode.substring(0, 1);
    const endLetter = endCode.substring(0, 1);

    // 字母必须在范围内
    if (codeLetter < startLetter || codeLetter > endLetter) {
      return false;
    }

    // 提取数字部分进行数值比较
    const codeNum = this.extractNumericPart(code);
    const startNum = this.extractNumericPart(startCode);
    const endNum = this.extractNumericPart(endCode);

    // 如果字母相同，使用数值比较；如果跨字母范围，只要字母在范围内即可
    if (codeLetter === startLetter && codeLetter === endLetter) {
      return codeNum >= startNum && codeNum <= endNum;
    }

    // 跨字母范围：检查数字部分是否在合理范围内
    return true;
  }

  /**
   * 提取编码的数字部分
   * 支持带字母前缀（ICD-10）和纯数字（ICD-9-CM-3）两种格式
   */
  private extractNumericPart(code: string): number {
    // 首先尝试匹配带字母前缀的格式 (ICD-10)
    const matchWithLetter = code.match(/^[A-Z](\d+)/i);
    if (matchWithLetter) {
      return parseInt(matchWithLetter[1], 10);
    }
    // 尝试纯数字格式 (ICD-9-CM-3 规范后)
    const matchDigits = code.match(/^(\d+)/);
    if (matchDigits) {
      return parseInt(matchDigits[1], 10);
    }
    return 0;
  }

  /**
   * 获取所有先期分组规则
   */
  getAllPreMdcRules(): PreMdcRule[] {
    return [...this.preMdcRules];
  }

  /**
   * 获取先期分组 MDC 码
   * 先期分组会覆盖普通 MDC 分类
   */
  getPreMdcMdcCode(preMdcCode: string): string {
    // 先期分组统一归入 MDCV（多发严重创伤）或相关专科 MDC
    // 这里根据先期分组类型返回对应 MDC
    const preMdcToMdcMap: Record<string, string> = {
      '00A': 'MDCP', // 器官移植 -> 感染性疾病的 MDC（因为移植后需要抗感染）
      '00B': 'MDCM', // 骨髓移植 -> 血液系统
      '00C': 'MDCB', // 先天性心脏病手术 -> 心血管系统
      '00D': 'MDCB', // 心脏手术 -> 心血管系统
      '00E': 'MDCB', // 主动脉手术 -> 心血管系统
      '00F': 'MDCA', // 脑血管手术 -> 神经系统
      '00G': 'MDCE', // 胰腺/肝移植 -> 肝胆系统
      '00H': 'MDCD', // 肾手术 -> 消化系统（泌尿归入消化）
      '00I': 'MDCK', // 血液净化 -> 内分泌系统
      '00J': 'MDCI', // 新生儿手术 -> 新生儿
      '00K': 'MDCP', // 感染性疾病手术 -> 感染性疾病
      '00L': 'MDCS', // 多发严重创伤 -> 创伤
      '00M': 'MDCC', // 呼吸机辅助 -> 呼吸系统
      '00N': 'MDCC', // ECMO -> 呼吸系统
    };

    return preMdcToMdcMap[preMdcCode] || 'MDCZ';
  }

  /**
   * 获取先期分组的 MDC 对象
   */
  getPreMdcMdc(preMdcCode: string): MDC | null {
    const mdcCode = this.getPreMdcMdcCode(preMdcCode);
    return this.mdcMap.get(mdcCode) || null;
  }

  /**
   * 获取匹配的先期分组名称
   */
  getPreMdcName(preMdcCode: string): string {
    const rule = this.preMdcRules.find(r => r.preMdcCode === preMdcCode);
    return rule ? rule.preMdcName : '';
  }
}
