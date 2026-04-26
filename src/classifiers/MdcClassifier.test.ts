/**
 * MdcClassifier 单元测试
 * 基于中国医保 DRG 分组规则的 MDC 分类
 */

import { MdcClassifier } from './MdcClassifier';

describe('MdcClassifier', () => {
  let classifier: MdcClassifier;

  beforeEach(() => {
    classifier = new MdcClassifier();
  });

  describe('classify', () => {
    // 心血管系统疾病 (I00-I99) -> MDCB
    it('应正确分类急性心肌梗死 (I21) 到 MDCB', () => {
      const result = classifier.classify('I21.0');
      expect(result).not.toBeNull();
      expect(result!.code).toBe('MDCB');
    });

    it('应正确分类心绞痛 (I20) 到 MDCB', () => {
      const result = classifier.classify('I20.9');
      expect(result).not.toBeNull();
      expect(result!.code).toBe('MDCB');
    });

    // 呼吸系统疾病 (J00-J99) -> MDCC
    it('应正确分类肺炎 (J12-J18) 到 MDCC', () => {
      expect(classifier.classify('J12.0')).not.toBeNull();
      expect(classifier.classify('J12.0')!.code).toBe('MDCC');
      expect(classifier.classify('J18.9')).not.toBeNull();
      expect(classifier.classify('J18.9')!.code).toBe('MDCC');
    });

    it('应正确分类 COPD (J44) 到 MDCC', () => {
      const result = classifier.classify('J44.0');
      expect(result).not.toBeNull();
      expect(result!.code).toBe('MDCC');
    });

    // 消化系统疾病 (K00-K67, K92-K93) -> MDCD
    it('应正确分类阑尾炎 (K35) 到 MDCD', () => {
      const result = classifier.classify('K35.0');
      expect(result).not.toBeNull();
      expect(result!.code).toBe('MDCD');
    });

    it('应正确分类腹股沟疝 (K40) 到 MDCD', () => {
      const result = classifier.classify('K40.0');
      expect(result).not.toBeNull();
      expect(result!.code).toBe('MDCD');
    });

    // 肝胆系统疾病 (K68-K91) -> MDCE
    it('应正确分类胆囊炎 (K80) 到 MDCE', () => {
      const result = classifier.classify('K80.0');
      expect(result).not.toBeNull();
      expect(result!.code).toBe('MDCE');
    });

    it('应正确分类胰腺炎 (K85) 到 MDCE', () => {
      const result = classifier.classify('K85.0');
      expect(result).not.toBeNull();
      expect(result!.code).toBe('MDCE');
    });

    // 肌肉骨骼系统疾病 (M00-M99) -> MDCF
    it('应正确分类髋关节置换 (M16) 到 MDCF', () => {
      const result = classifier.classify('M16.0');
      expect(result).not.toBeNull();
      expect(result!.code).toBe('MDCF');
    });

    it('应正确分类脊柱手术 (M47) 到 MDCF', () => {
      const result = classifier.classify('M47.0');
      expect(result).not.toBeNull();
      expect(result!.code).toBe('MDCF');
    });

    // 生殖系统疾病 (N00-N99) -> MDCG
    it('应正确分类子宫手术 (N70-N83) 到 MDCG', () => {
      expect(classifier.classify('N70.0')).not.toBeNull();
      expect(classifier.classify('N70.0')!.code).toBe('MDCG');
      expect(classifier.classify('N83.0')).not.toBeNull();
      expect(classifier.classify('N83.0')!.code).toBe('MDCG');
    });

    // 妊娠分娩 (O00-O99) -> MDCH
    it('应正确分类异位妊娠 (O00) 到 MDCH', () => {
      const result = classifier.classify('O00.0');
      expect(result).not.toBeNull();
      expect(result!.code).toBe('MDCH');
    });

    it('应正确分类剖宫产 (O80-O84) 到 MDCH', () => {
      expect(classifier.classify('O80.0')).not.toBeNull();
      expect(classifier.classify('O80.0')!.code).toBe('MDCH');
      expect(classifier.classify('O84.0')).not.toBeNull();
      expect(classifier.classify('O84.0')!.code).toBe('MDCH');
    });

    // 新生儿疾病 (P00-P96) -> MDCI
    it('应正确分类新生儿呼吸窘迫 (P22) 到 MDCI', () => {
      const result = classifier.classify('P22.0');
      expect(result).not.toBeNull();
      expect(result!.code).toBe('MDCI');
    });

    // 眼耳疾病 (H00-H95) -> MDCJ
    it('应正确分类白内障 (H25) 到 MDCJ', () => {
      const result = classifier.classify('H25.0');
      expect(result).not.toBeNull();
      expect(result!.code).toBe('MDCJ');
    });

    // 内分泌疾病 (E00-E90) -> MDCK
    it('应正确分类甲状腺手术 (E01-E07) 到 MDCK', () => {
      expect(classifier.classify('E01.0')).not.toBeNull();
      expect(classifier.classify('E01.0')!.code).toBe('MDCK');
      expect(classifier.classify('E07.0')).not.toBeNull();
      expect(classifier.classify('E07.0')!.code).toBe('MDCK');
    });

    // 皮肤疾病 (L00-L99) -> MDCL
    it('应正确分类疝气 (L40-L46) 到 MDCL', () => {
      const result = classifier.classify('L40.0');
      expect(result).not.toBeNull();
      expect(result!.code).toBe('MDCL');
    });

    // 肿瘤分类 (C00-D49) -> MDCA (按 ADRG 规则)
    it('应正确分类乳房手术 (C50) 到 MDCA (肿瘤归类)', () => {
      const result = classifier.classify('C50.0');
      expect(result).not.toBeNull();
      expect(result!.code).toBe('MDCA');
    });

    // 无效编码处理
    it('应对完全无效编码返回 null', () => {
      expect(classifier.classify('INVALID')).toBeNull();
      expect(classifier.classify('')).toBeNull();
      expect(classifier.classify('123')).toBeNull();
    });

    // IcdCode 对象支持
    it('应支持传入 IcdCode 对象', () => {
      const result = classifier.classify({ code: 'I21.0', name: '急性心肌梗死', type: 'diagnosis' });
      expect(result).not.toBeNull();
      expect(result!.code).toBe('MDCB');
    });
  });

  describe('getMdcCode', () => {
    it('应返回 MDC 代码字符串', () => {
      expect(classifier.getMdcCode('I21.0')).toBe('MDCB');
      expect(classifier.getMdcCode('J18.9')).toBe('MDCC');
    });

    it('对无效编码应返回 null', () => {
      expect(classifier.getMdcCode('INVALID')).toBeNull();
      expect(classifier.getMdcCode('')).toBeNull();
    });
  });

  describe('getAllMdcs', () => {
    it('应返回所有 MDC 列表', () => {
      const mdcs = classifier.getAllMdcs();
      expect(mdcs.length).toBeGreaterThan(0);
      expect(mdcs.some(m => m.code === 'MDCA')).toBe(true);
      expect(mdcs.some(m => m.code === 'MDCB')).toBe(true);
    });
  });

  describe('isValidIcdCode', () => {
    it('应正确验证有效 ICD-10 编码', () => {
      expect(classifier.isValidIcdCode('I61.0')).toBe(true);
      expect(classifier.isValidIcdCode('J18.9')).toBe(true);
      expect(classifier.isValidIcdCode('K35')).toBe(true);
    });

    it('应正确拒绝无效 ICD-10 编码', () => {
      expect(classifier.isValidIcdCode('')).toBe(false);
      expect(classifier.isValidIcdCode('123')).toBe(false);
      expect(classifier.isValidIcdCode('INVALID')).toBe(false);
    });
  });
});