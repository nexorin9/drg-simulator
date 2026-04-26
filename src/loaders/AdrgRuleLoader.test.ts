/**
 * AdrgRuleLoader 单元测试
 */

import { AdrgRuleLoader } from './AdrgRuleLoader';
import * as path from 'path';

describe('AdrgRuleLoader', () => {
  const loader = new AdrgRuleLoader(path.join(__dirname, '../../data'));

  beforeAll(async () => {
    await loader.loadFromCsv('adrg-rules-sample.csv');
  });

  describe('loadFromCsv', () => {
    it('应成功加载规则文件', () => {
      const rules = loader.getRules();
      expect(rules.length).toBeGreaterThan(0);
    });

    it('规则应包含必要的字段', () => {
      const rules = loader.getRules();
      for (const rule of rules) {
        expect(rule.adrgCode).toBeDefined();
        expect(rule.adrgName).toBeDefined();
        expect(rule.mdcCode).toBeDefined();
        expect(rule.mainDiagnosisRanges).toBeDefined();
      }
    });
  });

  describe('validate', () => {
    it('应通过验证', () => {
      const result = loader.validate();
      expect(result.valid).toBe(true);
      expect(result.errors.length).toBe(0);
    });
  });

  describe('getRulesByMdc', () => {
    it('应能根据 MDC 代码筛选规则', () => {
      const mdcBRules = loader.getRulesByMdc('MDCB');
      expect(mdcBRules.length).toBe(2); // BB1, BB2
      expect(mdcBRules.every(r => r.mdcCode === 'MDCB')).toBe(true);
    });
  });

  describe('getRuleByAdrg', () => {
    it('应能根据 ADRG 代码获取规则', () => {
      const rule = loader.getRuleByAdrg('AB1');
      expect(rule).toBeDefined();
      expect(rule?.adrgName).toBe('脑出血');
    });

    it('对于不存在的 ADRG 应返回 undefined', () => {
      const rule = loader.getRuleByAdrg('NOT_EXIST');
      expect(rule).toBeUndefined();
    });
  });

  describe('findMatchingAdrg', () => {
    it('应能找到匹配的 ADRG（脑出血）', () => {
      const matches = loader.findMatchingAdrg('I61.001');
      expect(matches.length).toBeGreaterThan(0);
      expect(matches.some(m => m.adrgCode === 'AB1')).toBe(true);
    });

    it('应能找到匹配的 ADRG（阑尾炎+手术）', () => {
      const matches = loader.findMatchingAdrg('K35.001', ['47.01']);
      expect(matches.length).toBeGreaterThan(0);
      expect(matches.some(m => m.adrgCode === 'DB1')).toBe(true);
    });

    it('主诊断不匹配应返回空数组', () => {
      const matches = loader.findMatchingAdrg('Z99.999');
      expect(matches.length).toBe(0);
    });
  });
});