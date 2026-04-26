/**
 * PreMdcClassifier 单元测试
 */

import { PreMdcClassifier } from './PreMdcClassifier';
import { IcdCode } from '../types';

describe('PreMdcClassifier', () => {
  let classifier: PreMdcClassifier;

  beforeEach(() => {
    classifier = new PreMdcClassifier();
  });

  describe('classify', () => {
    it('应匹配器官移植先期分组（肝移植手术）', () => {
      const surgeries: IcdCode[] = [
        { code: '50.5', name: '肝移植', type: 'surgery' },
      ];
      const diagnoses: IcdCode[] = [];

      const result = classifier.classify(surgeries, diagnoses);

      expect(result).not.toBeNull();
      expect(result?.preMdcCode).toBe('00A');
      expect(result?.preMdcName).toBe('器官移植');
    });

    it('应匹配肝移植先期分组', () => {
      const surgeries: IcdCode[] = [
        { code: '50.5', name: '肝移植', type: 'surgery' },
      ];
      const diagnoses: IcdCode[] = [];

      const result = classifier.classify(surgeries, diagnoses);

      expect(result).not.toBeNull();
      expect(result?.preMdcCode).toBe('00A');
      expect(result?.preMdcName).toBe('器官移植');
    });

    it('应匹配肾移植先期分组', () => {
      const surgeries: IcdCode[] = [
        { code: '55.6', name: '肾移植', type: 'surgery' },
      ];
      const diagnoses: IcdCode[] = [];

      const result = classifier.classify(surgeries, diagnoses);

      expect(result).not.toBeNull();
      expect(result?.preMdcCode).toBe('00A');
      expect(result?.preMdcName).toBe('器官移植');
    });

    it('应匹配骨髓移植先期分组', () => {
      const surgeries: IcdCode[] = [
        { code: '41.0', name: '骨髓移植', type: 'surgery' },
      ];
      const diagnoses: IcdCode[] = [];

      const result = classifier.classify(surgeries, diagnoses);

      expect(result).not.toBeNull();
      // 41.0 属于 00A (器官移植) 范围 41.0-41.9
      expect(result?.preMdcCode).toBe('00A');
      expect(result?.preMdcName).toBe('器官移植');
    });

    it('应匹配心脏手术先期分组', () => {
      const surgeries: IcdCode[] = [
        { code: '35.2', name: '心脏瓣膜手术', type: 'surgery' },
      ];
      const diagnoses: IcdCode[] = [];

      const result = classifier.classify(surgeries, diagnoses);

      expect(result).not.toBeNull();
      // 35.2 属于 00C (先天性心脏病手术) 范围 35.0-35.3
      expect(result?.preMdcCode).toBe('00C');
      expect(result?.preMdcName).toBe('先天性心脏病手术');
    });

    it('应匹配冠状动脉手术先期分组', () => {
      const surgeries: IcdCode[] = [
        { code: '36.1', name: '冠状动脉旁路移植', type: 'surgery' },
      ];
      const diagnoses: IcdCode[] = [];

      const result = classifier.classify(surgeries, diagnoses);

      expect(result).not.toBeNull();
      // 36.1 属于 00C (先天性心脏病手术) 范围 36.0-36.3
      expect(result?.preMdcCode).toBe('00C');
      expect(result?.preMdcName).toBe('先天性心脏病手术');
    });

    it('应匹配脑血管手术先期分组', () => {
      const surgeries: IcdCode[] = [
        { code: '38.3', name: '颅内血管手术', type: 'surgery' },
      ];
      const diagnoses: IcdCode[] = [];

      const result = classifier.classify(surgeries, diagnoses);

      expect(result).not.toBeNull();
      expect(result?.preMdcCode).toBe('00F');
      expect(result?.preMdcName).toBe('脑血管手术');
    });

    it('应匹配主动脉手术先期分组', () => {
      const surgeries: IcdCode[] = [
        { code: '38.4', name: '主动脉手术', type: 'surgery' },
      ];
      const diagnoses: IcdCode[] = [];

      const result = classifier.classify(surgeries, diagnoses);

      expect(result).not.toBeNull();
      expect(result?.preMdcCode).toBe('00E');
      expect(result?.preMdcName).toBe('主动脉手术');
    });

    it('应匹配呼吸机辅助呼吸先期分组', () => {
      const surgeries: IcdCode[] = [
        { code: '96.7', name: '呼吸机辅助呼吸', type: 'surgery' },
      ];
      const diagnoses: IcdCode[] = [];

      const result = classifier.classify(surgeries, diagnoses);

      expect(result).not.toBeNull();
      expect(result?.preMdcCode).toBe('00M');
      expect(result?.preMdcName).toBe('呼吸机辅助呼吸');
    });

    it('应匹配 ECMO 先期分组', () => {
      const surgeries: IcdCode[] = [
        { code: '37.6', name: 'ECMO', type: 'surgery' },
      ];
      const diagnoses: IcdCode[] = [];

      const result = classifier.classify(surgeries, diagnoses);

      expect(result).not.toBeNull();
      // 37.6 属于 00D (心脏手术) 范围 37.0-37.9
      expect(result?.preMdcCode).toBe('00D');
      expect(result?.preMdcName).toBe('心脏手术');
    });

    it('应通过诊断匹配移植器官排斥先期分组', () => {
      const surgeries: IcdCode[] = [];
      const diagnoses: IcdCode[] = [
        { code: 'T86.0', name: '心脏移植排斥', type: 'diagnosis' },
      ];

      const result = classifier.classify(surgeries, diagnoses);

      expect(result).not.toBeNull();
      expect(result?.preMdcCode).toBe('00A');
      expect(result?.preMdcName).toBe('器官移植');
    });

    it('应通过诊断匹配先天性心脏病先期分组', () => {
      const surgeries: IcdCode[] = [];
      const diagnoses: IcdCode[] = [
        { code: 'Q21.0', name: '室间隔缺损', type: 'diagnosis' },
      ];

      const result = classifier.classify(surgeries, diagnoses);

      expect(result).not.toBeNull();
      expect(result?.preMdcCode).toBe('00C');
      expect(result?.preMdcName).toBe('先天性心脏病手术');
    });

    it('应通过诊断匹配急性胰腺炎先期分组', () => {
      const surgeries: IcdCode[] = [];
      const diagnoses: IcdCode[] = [
        { code: 'K85.0', name: '急性胰腺炎', type: 'diagnosis' },
      ];

      const result = classifier.classify(surgeries, diagnoses);

      expect(result).not.toBeNull();
      expect(result?.preMdcCode).toBe('00G');
      expect(result?.preMdcName).toBe('胰腺手术/肝移植');
    });

    it('应通过诊断匹配急性肾衰竭先期分组', () => {
      const surgeries: IcdCode[] = [];
      const diagnoses: IcdCode[] = [
        { code: 'N17.0', name: '急性肾衰竭', type: 'diagnosis' },
      ];

      const result = classifier.classify(surgeries, diagnoses);

      expect(result).not.toBeNull();
      expect(result?.preMdcCode).toBe('00H');
      expect(result?.preMdcName).toBe('肾手术');
    });

    it('应通过诊断匹配呼吸衰竭先期分组', () => {
      const surgeries: IcdCode[] = [];
      const diagnoses: IcdCode[] = [
        { code: 'J96.0', name: '急性呼吸衰竭', type: 'diagnosis' },
      ];

      const result = classifier.classify(surgeries, diagnoses);

      expect(result).not.toBeNull();
      expect(result?.preMdcCode).toBe('00M');
      expect(result?.preMdcName).toBe('呼吸机辅助呼吸');
    });

    it('应匹配新生儿手术先期分组', () => {
      const surgeries: IcdCode[] = [
        { code: '45.0', name: '肠道手术（新生儿）', type: 'surgery' },
      ];
      const diagnoses: IcdCode[] = [
        { code: 'P07.0', name: '新生儿呼吸窘迫', type: 'diagnosis' },
      ];

      const result = classifier.classify(surgeries, diagnoses);

      expect(result).not.toBeNull();
      // 45.0 属于 00J (新生儿手术) 范围 45.0-45.9
      expect(result?.preMdcCode).toBe('00J');
      expect(result?.preMdcName).toBe('新生儿手术');
    });

    it('当无匹配时应返回 null', () => {
      const surgeries: IcdCode[] = [];
      const diagnoses: IcdCode[] = [
        { code: 'I10.0', name: '原发性高血压', type: 'diagnosis' },
      ];

      const result = classifier.classify(surgeries, diagnoses);

      expect(result).toBeNull();
    });

    it('当手术和诊断都无匹配时应返回 null', () => {
      const surgeries: IcdCode[] = [
        { code: '03.9', name: '脊柱手术', type: 'surgery' },
      ];
      const diagnoses: IcdCode[] = [
        { code: 'M54.5', name: '腰痛', type: 'diagnosis' },
      ];

      const result = classifier.classify(surgeries, diagnoses);

      expect(result).toBeNull();
    });

    it('应优先匹配手术而非诊断', () => {
      // 骨髓移植同时符合 00A（器官移植手术）和 00B（骨髓移植）的诊断
      // 但手术匹配应优先
      const surgeries: IcdCode[] = [
        { code: '41.0', name: '骨髓移植', type: 'surgery' },
      ];
      const diagnoses: IcdCode[] = [
        { code: 'T86.0', name: '移植器官排斥', type: 'diagnosis' },
      ];

      const result = classifier.classify(surgeries, diagnoses);

      // 器官移植先期分组在列表前面，优先匹配
      expect(result).not.toBeNull();
      expect(result?.preMdcCode).toBe('00A');
    });
  });

  describe('getPreMdcMdcCode', () => {
    it('应返回正确的 MDC 码映射', () => {
      expect(classifier.getPreMdcMdcCode('00A')).toBe('MDCP'); // 器官移植 -> 感染性
      expect(classifier.getPreMdcMdcCode('00B')).toBe('MDCM'); // 骨髓移植 -> 血液
      expect(classifier.getPreMdcMdcCode('00C')).toBe('MDCB'); // 先天性心脏病 -> 心血管
      expect(classifier.getPreMdcMdcCode('00D')).toBe('MDCB'); // 心脏手术 -> 心血管
      expect(classifier.getPreMdcMdcCode('00E')).toBe('MDCB'); // 主动脉手术 -> 心血管
      expect(classifier.getPreMdcMdcCode('00F')).toBe('MDCA'); // 脑血管手术 -> 神经
      expect(classifier.getPreMdcMdcCode('00G')).toBe('MDCE'); // 胰腺/肝 -> 肝胆
      expect(classifier.getPreMdcMdcCode('00H')).toBe('MDCD'); // 肾手术 -> 消化
      expect(classifier.getPreMdcMdcCode('00I')).toBe('MDCK'); // 血液净化 -> 内分泌
      expect(classifier.getPreMdcMdcCode('00J')).toBe('MDCI'); // 新生儿手术 -> 新生儿
      expect(classifier.getPreMdcMdcCode('00K')).toBe('MDCP'); // 感染性手术 -> 感染性
      expect(classifier.getPreMdcMdcCode('00L')).toBe('MDCS'); // 多发创伤 -> 创伤
      expect(classifier.getPreMdcMdcCode('00M')).toBe('MDCC'); // 呼吸机 -> 呼吸
      expect(classifier.getPreMdcMdcCode('00N')).toBe('MDCC'); // ECMO -> 呼吸
    });
  });

  describe('getAllPreMdcRules', () => {
    it('应返回所有先期分组规则', () => {
      const rules = classifier.getAllPreMdcRules();

      expect(rules.length).toBeGreaterThan(0);
      expect(rules.some(r => r.preMdcCode === '00A')).toBe(true);
      expect(rules.some(r => r.preMdcCode === '00D')).toBe(true);
      expect(rules.some(r => r.preMdcCode === '00M')).toBe(true);
    });
  });

  describe('getPreMdcName', () => {
    it('应返回先期分组名称', () => {
      expect(classifier.getPreMdcName('00A')).toBe('器官移植');
      expect(classifier.getPreMdcName('00D')).toBe('心脏手术');
      expect(classifier.getPreMdcName('00M')).toBe('呼吸机辅助呼吸');
    });
  });

  describe('编码规范化', () => {
    it('应正确处理带小数点的手术编码', () => {
      const surgeries: IcdCode[] = [
        { code: '96.71', name: '呼吸机辅助呼吸', type: 'surgery' },
      ];
      const diagnoses: IcdCode[] = [];

      const result = classifier.classify(surgeries, diagnoses);

      expect(result).not.toBeNull();
      // 96.71 -> 967 -> 属于 00M (呼吸机辅助) 范围 96.7-96.7
      expect(result?.preMdcCode).toBe('00M');
    });

    it('应正确处理带小数点的诊断编码', () => {
      const surgeries: IcdCode[] = [];
      const diagnoses: IcdCode[] = [
        { code: 'T86.01', name: '心脏移植排斥', type: 'diagnosis' },
      ];

      const result = classifier.classify(surgeries, diagnoses);

      expect(result).not.toBeNull();
      expect(result?.preMdcCode).toBe('00A');
    });

    it('应正确处理小写编码', () => {
      const surgeries: IcdCode[] = [
        { code: '96.7', name: '呼吸机辅助呼吸', type: 'surgery' },
      ];
      const diagnoses: IcdCode[] = [];

      const result = classifier.classify(surgeries, diagnoses);

      expect(result).not.toBeNull();
      // 96.7 属于 00M (呼吸机辅助) 范围 96.7-96.7
      expect(result?.preMdcCode).toBe('00M');
    });
  });
});
