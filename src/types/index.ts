/**
 * DRG 数据模型类型定义
 */

// MDC（主要诊断大类）
export interface MDC {
  code: string;           // MDC 编码，如 "MDCA"
  name: string;           // MDC 名称，如 "神经系统疾病及功能障碍"
  description?: string;   // 描述
}

// ADRG（核心诊断相关组）
export interface ADRG {
  code: string;           // ADRG 编码，如 "AB1"
  name: string;           // ADRG 名称，如 "脑出血"
  mdcCode: string;        // 所属 MDC 编码
  description?: string;   // 描述
}

// DRG（诊断相关组）
export interface DRG {
  code: string;           // DRG 编码，如 "AA1"
  name: string;           // DRG 名称，如 "脑出血，伴重要合并症"
  adrgCode: string;       // 所属 ADRG 编码
  mdcCode: string;        // 所属 MDC 编码
  paymentStandard?: PaymentStandard; // 支付标准
  description?: string;   // 描述
}

// ADRG 规则
export interface AdrgRule {
  adrgCode: string;       // ADRG 编码
  adrgName: string;       // ADRG 名称
  mdcCode: string;        // 所属 MDC
  // 主要诊断条件（ICD-10 编码范围）
  mainDiagnosisRanges: IcdRange[];
  // 手术操作条件（ICD-9-CM-3 编码范围）
  surgeryRanges: IcdRange[];
  // 其他准入条件
  otherConditions: RuleCondition[];
  // 排除条件
  exclusionConditions: RuleCondition[];
}

// ICD 编码范围
export interface IcdRange {
  startCode: string;      // 起始编码
  endCode: string;        // 结束编码
  description?: string;   // 编码范围描述
}

// 规则条件
export interface RuleCondition {
  type: 'diagnosis' | 'surgery' | 'age' | 'gender' | 'other';
  code?: string;          // 编码
  operator?: 'eq' | 'neq' | 'gt' | 'lt' | 'in' | 'between';
  value?: string | number | string[] | number[];
  description?: string;   // 条件描述
}

// 支付标准
export interface PaymentStandard {
  drgCode: string;        // DRG 编码
  cityCode: string;        // 地市编码
  cityName: string;        // 地市名称
  basePayment: number;     // 基础支付金额
  adjustFactors?: PaymentAdjustFactor[]; // 调整因素
}

// 支付调整因素
export interface PaymentAdjustFactor {
  factorType: 'age' | 'gender' | 'complexity' | 'days';
  factorValue: string | number;
  adjustRate: number;     // 调整比率
}

// 患者病例输入
export interface PatientCase {
  patientId?: string;     // 患者ID（可选）
  gender: 'M' | 'F';      // 性别
  age: number;            // 年龄
  admissionType: 'emergency' | 'urgent' | 'elective'; // 入院类型
  mainDiagnosis: IcdCode;  // 主诊断
  secondaryDiagnoses?: IcdCode[]; // 其他诊断（并发症/合并症）
  surgeries?: IcdCode[];  // 手术操作
  totalCost?: number;     // 实际总费用（用于回测验证）
}

// ICD 编码
export interface IcdCode {
  code: string;           // 编码，如 "I10.05"
  name: string;           // 编码名称
  type: 'diagnosis' | 'surgery';
}

// 分组结果
export interface GradingResult {
  success: boolean;
  mdc?: MDC;
  adrg?: ADRG;
  adrgMatched?: boolean;
  drg?: DRG;
  finalDrg?: DRG;
  payment?: number;
  rankInGroup?: number;
  totalInGroup?: number;
  errorMessage?: string;
  matchDetails?: string[];
}

// What-if 方案结果
export interface WhatIfResult {
  scenarioId: string;
  scenarioName: string;
  mainDiagnosis: IcdCode;
  surgeries: IcdCode[];
  gradingResult: GradingResult;
  estimatedPayment: number;
  rankInGroup: number;
  totalInGroup: number;
  savings?: number;       // 与基线方案相比的节省金额
}

// What-if 引擎输入
export interface WhatIfInput {
  patientCase: PatientCase;
  scenarios: WhatIfScenario[];
}

// What-if 场景
export interface WhatIfScenario {
  id: string;
  name: string;
  mainDiagnosis: IcdCode;
  surgeries: IcdCode[];
  secondaryDiagnoses?: IcdCode[];
}

// 回测验证结果
export interface BacktestResult {
  totalCases: number;
  matchedCases: number;
  accuracy: number;
  averageError: number;
  errorDistribution: { [key: string]: number };
  typicalErrors: TypicalError[];
}

// 典型错误
export interface TypicalError {
  caseId: string;
  expectedDrg: string;
  actualDrg: string;
  errorType: string;
  description: string;
}

// ICD 版本
export type IcdVersion = 'ICD-10' | 'ICD-9-CM-3';

// 配置选项
export interface SimulatorConfig {
  dataPath: string;
  cityCode: string;
  logLevel: 'DEBUG' | 'INFO' | 'WARN' | 'ERROR';
  mockMode: boolean;
}