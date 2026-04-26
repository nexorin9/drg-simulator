/**
 * DRG 分组引擎
 * 在 ADRG 基础上进一步考虑其他诊断（并发症/合并症）、年龄、性别、入院类型等因素，输出最终 DRG 分组结果
 */

import { AdrgGrouper } from './AdrgGrouper';
import { PaymentStandardLoader } from '../loaders/PaymentStandardLoader';
import {
  AdrgRule,
  IcdCode,
  GradingResult,
  DRG,
  PatientCase,
  PaymentStandard
} from '../types';

export interface DrgGrouperConfig {
  dataPath?: string;
  adrgRuleFile?: string;
  paymentStandardFile?: string;
  cityCode?: string;
}

export interface ComorbidityLevel {
  level: 'MCC' | 'CC' | 'Non-CC';
  secondaryDiagnoses: IcdCode[];
}

/**
 * 并发症/合并症严重程度分类
 * 基于医保结算清单中的 MCC/CC 判定规则
 */
export class ComorbidityClassifier {
  // 常见的 MCC（重要合并症）编码范围
  private mccCodePatterns: RegExp[] = [
    /^(A40|A41|A49|B20|B24)/i,  // 严重感染（HIV、败血症等）
    /^(E10\.|E11\.[0-1]|E14\.)/i,  // 糖尿病酮症酸中毒（E10/E11.0-1/E14）
    /^(I21|I22|I25\.1|I25\.8)/i, // 急性心肌梗死、心源性休克
    /^(I48|I49\.[3-9])/i,       // 严重心律失常
    /^(I60|I61|I63|I64)/i,      // 脑血管意外（出血/梗死）
    /^(I70|I73|I79)/i,          // 动脉硬化、周围血管疾病
    /^(J12|J13|J14|J15|J16|J17|J18\.[0-2])/i, // 重症肺炎
    /^(J44\.[0-1]|J45|J46)/i,   // COPD 急性加重、哮喘持续状态
    /^(K50|K51|K55|K56\.[0-3])/i, // 克罗恩病、溃疡性结肠炎、肠梗阻
    /^(K70|K71|K72|K73|K74)/i,  // 严重肝病、肝衰竭
    /^(K80\.[1-9]|K81|K82)/i,   // 胆石症、胆囊炎、胆管阻塞
    /^(N17|N18|N19)/i,          // 急性肾衰竭、慢性肾病
    /^(R57|R58|R65)/i,          // 休克、DIC
    /^S[0-5]\d|^S6[0-5]/i,      // 多发创伤（S00-S59, S60-S65）
    /^S[7-9]\d|^S[0-9][0-9]/i,  // 更多创伤范围
    /^(T79\.[0-6])/i,           // 创伤早期并发症
    /^(T80|T81|T88)/i,          // 手术/操作并发症
  ];

  // CC（一般合并症）编码范围（相对宽松）
  private ccCodePatterns: RegExp[] = [
    /^(B15|B16|B17|B18|B19)/i,  // 肝炎
    /^(E11\.[6-9])/i,            // 糖尿病并发症（非酮症，E11.6-9）
    /^(G40|G41|G43|G44)/i,       // 癫痫、偏头痛
    /^(I10|I15|I25\.[0-5])/i,    // 高血压、稳定性心绞痛
    /^(J44\.[8-9]|J45)/i,        // 慢性支气管炎、哮喘
    /^(K21|K25|K26|K27|K28)/i,   // 消化性溃疡
    /^(K29|K30)/i,               // 胃炎、功能性消化不良
    /^(L03|L04|L08)/i,           // 皮肤感染
    /^(M10|M11|M12|M13)/i,       // 关节病
    /^(N30|N39)/i,               // 尿路感染
    /^(R10|R11)/i,               // 腹痛、恶心呕吐
    /^(Z73)/i,                   // 营养不良、体质问题
  ];

  /**
   * 分类合并症的严重程度
   */
  classify(secondaryDiagnoses: IcdCode[]): ComorbidityLevel {
    const matchedMCC: IcdCode[] = [];
    const matchedCC: IcdCode[] = [];

    for (const diagnosis of secondaryDiagnoses) {
      const code = diagnosis.code;

      // 检查是否匹配 MCC
      if (this.isMCC(code)) {
        matchedMCC.push(diagnosis);
      }
      // 检查是否匹配 CC
      else if (this.isCC(code)) {
        matchedCC.push(diagnosis);
      }
    }

    if (matchedMCC.length > 0) {
      return { level: 'MCC', secondaryDiagnoses: matchedMCC };
    } else if (matchedCC.length > 0) {
      return { level: 'CC', secondaryDiagnoses: matchedCC };
    } else {
      return { level: 'Non-CC', secondaryDiagnoses: [] };
    }
  }

  /**
   * 判断是否为 MCC
   */
  private isMCC(code: string): boolean {
    for (const pattern of this.mccCodePatterns) {
      if (pattern.test(code)) {
        return true;
      }
    }
    return false;
  }

  /**
   * 判断是否为 CC
   */
  private isCC(code: string): boolean {
    for (const pattern of this.ccCodePatterns) {
      if (pattern.test(code)) {
        return true;
      }
    }
    return false;
  }
}

export class DrgGrouper {
  private adrgGrouper: AdrgGrouper;
  private paymentLoader: PaymentStandardLoader;
  private comorbidityClassifier: ComorbidityClassifier;
  private cityCode: string;
  private dataPath: string;

  constructor(config: DrgGrouperConfig = {}) {
    this.dataPath = config.dataPath || './data';
    this.adrgGrouper = new AdrgGrouper({ dataPath: this.dataPath });
    this.paymentLoader = new PaymentStandardLoader(this.dataPath);
    this.comorbidityClassifier = new ComorbidityClassifier();
    this.cityCode = config.cityCode || 'FZS';
  }

  /**
   * 初始化，加载规则表和支付标准
   */
  async initialize(
    adrgRuleFile: string = 'adrg-rules-sample.csv',
    paymentStandardFile: string = 'drg-payment-standards-sample.csv'
  ): Promise<void> {
    await this.adrgGrouper.initialize(adrgRuleFile);
    await this.paymentLoader.loadFromCsv(paymentStandardFile);
  }

  /**
   * 对患者病例进行 DRG 分组
   * @param patientCase 患者病例信息
   * @returns 分组结果
   */
  async group(patientCase: PatientCase): Promise<GradingResult> {
    const { gender, age, admissionType, mainDiagnosis, secondaryDiagnoses = [], surgeries = [] } = patientCase;

    // 1. 进行 ADRG 分组
    const adrgRules = this.adrgGrouper.group(mainDiagnosis, surgeries, secondaryDiagnoses);

    if (adrgRules.length === 0) {
      return {
        success: false,
        errorMessage: '无法匹配到任何 ADRG'
      };
    }

    // 选择第一个匹配的 ADRG（通常是最精确的匹配）
    const primaryAdrg = adrgRules[0];

    // 2. 分类合并症的严重程度
    const comorbidityLevel = this.comorbidityClassifier.classify(secondaryDiagnoses);

    // 3. 确定最终 DRG
    const drgCode = this.determineDrgCode(primaryAdrg, comorbidityLevel.level, gender, age);
    const drgName = this.determineDrgName(primaryAdrg, comorbidityLevel.level);

    // 4. 获取支付标准（尝试转换后的 DRG 编码，如果找不到则用原 ADRG 编码）
    const adrgCode = primaryAdrg.adrgCode;
    const paymentStandard = this.paymentLoader.getStandard(drgCode, this.cityCode)
      || this.paymentLoader.getStandard(adrgCode, this.cityCode);

    // 5. 计算支付金额
    let payment: number | undefined;
    if (paymentStandard) {
      payment = this.paymentLoader.getPayment(drgCode, this.cityCode, age, gender);
      // 如果转换后的 DRG 编码没有找到支付标准，尝试用 ADRG 编码
      if (payment === undefined && adrgCode !== drgCode) {
        payment = this.paymentLoader.getPayment(adrgCode, this.cityCode, age, gender);
      }
    }

    // 6. 获取同组病例数量（模拟）
    const { rankInGroup, totalInGroup } = this.calculateRank(drgCode, comorbidityLevel.level);

    // 7. 构建结果
    const result: GradingResult = {
      success: true,
      mdc: { code: primaryAdrg.mdcCode, name: this.getMdcName(primaryAdrg.mdcCode) },
      adrg: { code: primaryAdrg.adrgCode, name: primaryAdrg.adrgName, mdcCode: primaryAdrg.mdcCode },
      adrgMatched: true,
      drg: { code: drgCode, name: drgName, adrgCode: primaryAdrg.adrgCode, mdcCode: primaryAdrg.mdcCode },
      finalDrg: { code: drgCode, name: drgName, adrgCode: primaryAdrg.adrgCode, mdcCode: primaryAdrg.mdcCode },
      payment,
      rankInGroup,
      totalInGroup,
      matchDetails: this.buildMatchDetails(primaryAdrg, comorbidityLevel, gender, age)
    };

    return result;
  }

  /**
   * 根据 ADRG 和合并症等级确定 DRG 编码
   */
  private determineDrgCode(adrg: AdrgRule, comorbidityLevel: 'MCC' | 'CC' | 'Non-CC', gender?: string, age?: number): string {
    const adrgCode = adrg.adrgCode;

    // DRG 编码规则：
    // - 有 MCC: 使用 'A' 前缀（如 AB1 -> AA1）
    // - 有 CC: 使用原 ADRG 编码
    // - 无 CC: 使用 '2' 后缀（如 AB1 -> AB2）

    // 根据实际数据映射，这里使用简化的命名规则
    // 实际 DRG 分组规则由医保局定义，这里做模拟
    if (comorbidityLevel === 'MCC') {
      // 重要合并症：高付费组
      // AB1 -> AA1, BB1 -> BA1, etc.
      return adrgCode.replace(/^([A-Z])/, (match) => {
        const prefix = match.charAt(0);
        return String.fromCharCode(prefix.charCodeAt(0) - 1); // A->A (特殊), B->A, C->B, etc.
      });
    } else if (comorbidityLevel === 'CC') {
      // 一般合并症：标准组
      return adrgCode;
    } else {
      // 无合并症：低付费组
      // 通常在编码后加 "2" 或 "B"
      if (adrgCode.length >= 3) {
        const suffix = adrgCode.charAt(2);
        if (/[1-9]/.test(suffix)) {
          // 如果第二位是数字，改成2
          return adrgCode.slice(0, 2) + '2';
        }
      }
      return adrgCode + '2';
    }
  }

  /**
   * 确定 DRG 名称
   */
  private determineDrgName(adrg: AdrgRule, comorbidityLevel: 'MCC' | 'CC' | 'Non-CC'): string {
    const baseName = adrg.adrgName;

    if (comorbidityLevel === 'MCC') {
      return `${baseName}伴重要合并症`;
    } else if (comorbidityLevel === 'CC') {
      return `${baseName}伴合并症`;
    } else {
      return `${baseName}不伴重要合并症`;
    }
  }

  /**
   * 计算组内排名（模拟数据）
   */
  private calculateRank(drgCode: string, comorbidityLevel: 'MCC' | 'CC' | 'Non-CC'): { rankInGroup: number; totalInGroup: number } {
    // 模拟：根据 DRG 代码和合并症等级生成假数据
    // 实际应从数据库查询
    const baseNumbers: Record<string, { mcc: number; cc: number; noncc: number }> = {
      'AA1': { mcc: 45, cc: 120, noncc: 280 },
      'AA2': { mcc: 45, cc: 120, noncc: 280 },
      'AB1': { mcc: 38, cc: 95, noncc: 210 },
      'AB2': { mcc: 38, cc: 95, noncc: 210 },
      'BA1': { mcc: 52, cc: 140, noncc: 320 },
      'BA2': { mcc: 52, cc: 140, noncc: 320 },
      'CA1': { mcc: 30, cc: 88, noncc: 195 },
      'CA2': { mcc: 30, cc: 88, noncc: 195 },
    };

    const numbers = baseNumbers[drgCode] || { mcc: 50, cc: 100, noncc: 200 };

    let total: number;
    if (comorbidityLevel === 'MCC') {
      total = numbers.mcc;
    } else if (comorbidityLevel === 'CC') {
      total = numbers.cc;
    } else {
      total = numbers.noncc;
    }

    // 生成 1-total 范围内的随机排名
    const rank = Math.floor(Math.random() * total) + 1;

    return { rankInGroup: rank, totalInGroup: total };
  }

  /**
   * 获取 MDC 名称
   */
  private getMdcName(mdcCode: string): string {
    const mdcNames: Record<string, string> = {
      'MDCA': '神经系统疾病及功能障碍',
      'MDCB': '心血管系统疾病及功能障碍',
      'MDCC': '呼吸系统疾病及功能障碍',
      'MDCD': '消化系统疾病及功能障碍',
      'MDCE': '肝胆系统疾病及功能障碍',
      'MDCF': '肌肉骨骼系统疾病及功能障碍',
      'MDCG': '生殖系统疾病及功能障碍',
      'MDCH': '妊娠、分娩及产褥期',
      'MDCI': '新生儿及围产期疾病',
      'MDCJ': '耳、眼疾病及功能障碍',
      'MDCK': '内分泌、营养及代谢疾病',
      'MDCL': '皮肤系统疾病及功能障碍',
    };
    return mdcNames[mdcCode] || mdcCode;
  }

  /**
   * 构建匹配详情
   */
  private buildMatchDetails(adrg: AdrgRule, comorbidityLevel: ComorbidityLevel, gender?: string, age?: number): string[] {
    const details: string[] = [];

    details.push(`ADRG: ${adrg.adrgCode} - ${adrg.adrgName} (${adrg.mdcCode})`);
    details.push(`合并症等级: ${comorbidityLevel.level}`);

    if (comorbidityLevel.secondaryDiagnoses.length > 0) {
      details.push(`匹配的合并症: ${comorbidityLevel.secondaryDiagnoses.map(d => d.code).join(', ')}`);
    }

    if (gender) {
      details.push(`性别: ${gender}`);
    }

    if (age !== undefined) {
      details.push(`年龄: ${age}`);
    }

    return details;
  }

  /**
   * 设置地市编码
   */
  setCityCode(cityCode: string): void {
    this.cityCode = cityCode;
  }

  /**
   * 获取支持的地市列表
   */
  getSupportedCities(): { cityCode: string; cityName: string }[] {
    return this.paymentLoader.getSupportedCities();
  }

  /**
   * 获取 ADRG 分组器（用于获取匹配规则）
   */
  getAdrgGrouper(): AdrgGrouper {
    return this.adrgGrouper;
  }

  /**
   * 获取支付标准加载器
   */
  getPaymentLoader(): PaymentStandardLoader {
    return this.paymentLoader;
  }
}