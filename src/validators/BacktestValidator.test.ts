/**
 * BacktestValidator 单元测试
 */

import { BacktestValidator } from './BacktestValidator';
import { PatientCase, WhatIfScenario, IcdCode } from '../types';

describe('BacktestValidator', () => {
  let validator: BacktestValidator;

  beforeAll(async () => {
    validator = new BacktestValidator({ dataPath: './data' });
    await validator.initialize(
      'adrg-rules-sample.csv',
      'drg-payment-standards-sample.csv'
    );
  });

  describe('loadHistoricalCases', () => {
    it('should load historical cases from JSON file', async () => {
      const cases = await validator.loadHistoricalCases('historical-cases.json');

      expect(cases).toBeDefined();
      expect(Array.isArray(cases)).toBe(true);
      expect(cases.length).toBeGreaterThan(0);

      // 验证数据结构
      const firstCase = cases[0];
      expect(firstCase.caseId).toBeDefined();
      expect(firstCase.patientCase).toBeDefined();
      expect(firstCase.expectedDrg).toBeDefined();
    });

    it('should throw error if file does not exist', async () => {
      await expect(validator.loadHistoricalCases('non-existent.json'))
        .rejects.toThrow('历史病例文件不存在');
    });
  });

  describe('runBacktest', () => {
    it('should run backtest on historical cases', async () => {
      const cases = await validator.loadHistoricalCases('historical-cases.json');

      // 使用前 5 个病例进行快速测试
      const testCases = cases.slice(0, 5);

      const result = await validator.runBacktest(testCases);

      expect(result).toBeDefined();
      expect(result.totalCases).toBe(5);
      expect(result.matchedCases).toBeGreaterThanOrEqual(0);
      expect(result.accuracy).toBeGreaterThanOrEqual(0);
      expect(result.accuracy).toBeLessThanOrEqual(1);
      expect(result.errorDistribution).toBeDefined();
      expect(typeof result.averageError).toBe('number');
    });

    it('should handle empty cases array', async () => {
      const result = await validator.runBacktest([]);

      expect(result.totalCases).toBe(0);
      expect(result.matchedCases).toBe(0);
      expect(result.accuracy).toBe(0);
    });

    it('should calculate error distribution correctly', async () => {
      const cases = await validator.loadHistoricalCases('historical-cases.json');
      const testCases = cases.slice(0, 10);

      const result = await validator.runBacktest(testCases);

      // 验证错误分布总和等于总病例数
      const totalErrors = Object.values(result.errorDistribution)
        .reduce((sum, count) => sum + count, 0);
      expect(totalErrors).toBe(testCases.length);
    });
  });

  describe('formatAsReport', () => {
    it('should format backtest result as readable report', async () => {
      const cases = await validator.loadHistoricalCases('historical-cases.json');
      const testCases = cases.slice(0, 3);

      const result = await validator.runBacktest(testCases);
      const report = validator.formatAsReport(result);

      expect(report).toContain('DRG 分组回测验证报告');
      expect(report).toContain('总病例数');
      expect(report).toContain('匹配病例数');
      expect(report).toContain('准确率');
      expect(report).toContain('错误分布');
    });

    it('should show typical errors in report', async () => {
      const cases = await validator.loadHistoricalCases('historical-cases.json');
      const testCases = cases.slice(0, 5);

      const result = await validator.runBacktest(testCases);
      const report = validator.formatAsReport(result);

      // 如果有不匹配的情况，应该显示典型错误
      if (result.typicalErrors.length > 0) {
        expect(report).toContain('典型错误案例');
      }
    });
  });

  describe('formatAsJson', () => {
    it('should format backtest result as JSON', async () => {
      const cases = await validator.loadHistoricalCases('historical-cases.json');
      const testCases = cases.slice(0, 2);

      const result = await validator.runBacktest(testCases);
      const json = validator.formatAsJson(result);

      expect(json).toBeDefined();

      // 验证是有效的 JSON
      const parsed = JSON.parse(json);
      expect(parsed.totalCases).toBe(testCases.length);
    });
  });

  describe('isAccuracyThresholdMet', () => {
    it('should return true if accuracy meets threshold', async () => {
      // 创建一个 100% 准确率的结果
      const mockResult = {
        totalCases: 5,
        matchedCases: 5,
        accuracy: 1.0,
        averageError: 0,
        errorDistribution: { match: 5 },
        typicalErrors: []
      };

      expect(validator.isAccuracyThresholdMet(mockResult)).toBe(true);
    });

    it('should return false if accuracy is below threshold', async () => {
      // 创建一个低于阈值的准确率结果
      const mockResult = {
        totalCases: 10,
        matchedCases: 5,
        accuracy: 0.5,
        averageError: 1000,
        errorDistribution: { match: 5, mismatch: 5 },
        typicalErrors: []
      };

      expect(validator.isAccuracyThresholdMet(mockResult)).toBe(false);
    });

    it('should use configurable threshold', async () => {
      const customValidator = new BacktestValidator({ accuracyThreshold: 0.6 });

      const mockResult = {
        totalCases: 10,
        matchedCases: 7,
        accuracy: 0.7,
        averageError: 500,
        errorDistribution: { match: 7, mismatch: 3 },
        typicalErrors: []
      };

      expect(customValidator.isAccuracyThresholdMet(mockResult)).toBe(true);
    });
  });

  describe('backtest with known cases', () => {
    it('should validate stroke case H006', async () => {
      const cases = await validator.loadHistoricalCases('historical-cases.json');
      const strokeCase = cases.find(c => c.caseId === 'H006');

      if (strokeCase) {
        const result = await validator.runBacktest([strokeCase]);
        console.log('H006 Stroke case result:', JSON.stringify(result, null, 2));
        expect(result.totalCases).toBe(1);
      }
    });

    it('should validate appendicitis case H002', async () => {
      const cases = await validator.loadHistoricalCases('historical-cases.json');
      const appendicitisCase = cases.find(c => c.caseId === 'H002');

      if (appendicitisCase) {
        const result = await validator.runBacktest([appendicitisCase]);
        console.log('H002 Appendicitis case result:', JSON.stringify(result, null, 2));
        expect(result.totalCases).toBe(1);
      }
    });
  });
});
