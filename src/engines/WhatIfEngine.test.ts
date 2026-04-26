/**
 * WhatIfEngine 单元测试
 */

import { WhatIfEngine } from './WhatIfEngine';
import { PatientCase, WhatIfScenario, IcdCode } from '../types';

describe('WhatIfEngine', () => {
  let engine: WhatIfEngine;

  beforeAll(async () => {
    engine = new WhatIfEngine({ dataPath: './data' });
    await engine.initialize(
      'adrg-rules-sample.csv',
      'drg-payment-standards-sample.csv'
    );
  });

  describe('runWhatIf', () => {
    it('should run what-if analysis with single scenario', async () => {
      const patientCase: PatientCase = {
        gender: 'M',
        age: 65,
        admissionType: 'emergency',
        mainDiagnosis: { code: 'I63.0', name: '脑梗死', type: 'diagnosis' },
        secondaryDiagnoses: [
          { code: 'E11.6', name: '糖尿病神经病变', type: 'diagnosis' }
        ],
        surgeries: []
      };

      const scenarios: WhatIfScenario[] = [
        {
          id: 'S1',
          name: '保守治疗',
          mainDiagnosis: { code: 'I63.0', name: '脑梗死', type: 'diagnosis' },
          surgeries: []
        }
      ];

      const results = await engine.runWhatIf({ patientCase, scenarios });

      expect(results).toHaveLength(1);
      expect(results[0].scenarioId).toBe('S1');
      expect(results[0].scenarioName).toBe('保守治疗');
      // I63 matches AB2 (脑梗死) without surgery requirement
      expect(results[0].gradingResult.adrg?.code).toBe('AB2');
    });

    it('should run what-if analysis with multiple scenarios', async () => {
      const patientCase: PatientCase = {
        gender: 'M',
        age: 65,
        admissionType: 'emergency',
        mainDiagnosis: { code: 'I63.0', name: '脑梗死', type: 'diagnosis' },
        secondaryDiagnoses: [],
        surgeries: []
      };

      const scenarios: WhatIfScenario[] = [
        {
          id: 'S1',
          name: '保守治疗',
          mainDiagnosis: { code: 'I63.0', name: '脑梗死', type: 'diagnosis' },
          surgeries: []
        },
        {
          id: 'S2',
          name: '溶栓治疗',
          mainDiagnosis: { code: 'I63.0', name: '脑梗死', type: 'diagnosis' },
          surgeries: [{ code: '99.1', name: '溶栓治疗', type: 'surgery' }]
        },
        {
          id: 'S3',
          name: '取栓手术',
          mainDiagnosis: { code: 'I63.0', name: '脑梗死', type: 'diagnosis' },
          surgeries: [{ code: '38.01', name: '脑动脉取栓术', type: 'surgery' }]
        }
      ];

      const results = await engine.runWhatIf({ patientCase, scenarios });

      expect(results).toHaveLength(3);
      expect(results[0].scenarioId).toBe('S1');
      expect(results[1].scenarioId).toBe('S2');
      expect(results[2].scenarioId).toBe('S3');
      // I63 -> AB2 (脑梗死)
      expect(results[0].gradingResult.adrg?.code).toBe('AB2');
    });

    it('should handle scenarios with different diagnoses', async () => {
      const patientCase: PatientCase = {
        gender: 'F',
        age: 45,
        admissionType: 'elective',
        mainDiagnosis: { code: 'J12.0', name: '肺炎', type: 'diagnosis' },
        secondaryDiagnoses: [],
        surgeries: []
      };

      const scenarios: WhatIfScenario[] = [
        {
          id: 'S1',
          name: '门诊治疗',
          mainDiagnosis: { code: 'J12.0', name: '肺炎', type: 'diagnosis' },
          surgeries: []
        },
        {
          id: 'S2',
          name: '住院治疗',
          mainDiagnosis: { code: 'J12.0', name: '肺炎', type: 'diagnosis' },
          surgeries: [{ code: '93.9', name: '呼吸治疗', type: 'surgery' }]
        }
      ];

      const results = await engine.runWhatIf({ patientCase, scenarios });

      expect(results).toHaveLength(2);
      // J12 matches CB1 (肺炎) without surgery requirement
      expect(results[0].gradingResult.adrg?.code).toBe('CB1');
      // With surgery, still matches CB1
      expect(results[1].gradingResult.adrg?.code).toBe('CB1');
    });
  });

  describe('sortResults', () => {
    it('should sort results by payment ascending', async () => {
      const patientCase: PatientCase = {
        gender: 'M',
        age: 65,
        admissionType: 'emergency',
        mainDiagnosis: { code: 'I21.0', name: '急性前壁心肌梗死', type: 'diagnosis' },
        secondaryDiagnoses: [],
        surgeries: []
      };

      const scenarios: WhatIfScenario[] = [
        {
          id: 'S1',
          name: '方案A',
          mainDiagnosis: { code: 'I21.0', name: '急性前壁心肌梗死', type: 'diagnosis' },
          surgeries: []
        }
      ];

      const results = await engine.runWhatIf({ patientCase, scenarios });
      const sorted = engine.sortResults(results, 'payment-asc');

      expect(sorted).toHaveLength(1);
      expect(sorted[0].scenarioId).toBe('S1');
    });

    it('should sort results by rank ascending', async () => {
      const mockResults = [
        {
          scenarioId: 'S1',
          scenarioName: '方案1',
          mainDiagnosis: { code: 'I21.0', name: 'test', type: 'diagnosis' as const },
          surgeries: [],
          gradingResult: { success: true, payment: 10000, rankInGroup: 50, totalInGroup: 200 },
          estimatedPayment: 10000,
          rankInGroup: 50,
          totalInGroup: 200
        },
        {
          scenarioId: 'S2',
          scenarioName: '方案2',
          mainDiagnosis: { code: 'I21.0', name: 'test', type: 'diagnosis' as const },
          surgeries: [],
          gradingResult: { success: true, payment: 8000, rankInGroup: 10, totalInGroup: 200 },
          estimatedPayment: 8000,
          rankInGroup: 10,
          totalInGroup: 200
        },
        {
          scenarioId: 'S3',
          scenarioName: '方案3',
          mainDiagnosis: { code: 'I21.0', name: 'test', type: 'diagnosis' as const },
          surgeries: [],
          gradingResult: { success: true, payment: 12000, rankInGroup: 100, totalInGroup: 200 },
          estimatedPayment: 12000,
          rankInGroup: 100,
          totalInGroup: 200
        }
      ];

      const sortedByRank = engine.sortResults(mockResults as any, 'rank-asc');
      expect(sortedByRank[0].scenarioId).toBe('S2');
      expect(sortedByRank[1].scenarioId).toBe('S1');
      expect(sortedByRank[2].scenarioId).toBe('S3');
    });
  });

  describe('formatAsTable', () => {
    it('should format results as table', async () => {
      const patientCase: PatientCase = {
        gender: 'M',
        age: 65,
        admissionType: 'emergency',
        mainDiagnosis: { code: 'I21.0', name: '急性前壁心肌梗死', type: 'diagnosis' },
        secondaryDiagnoses: [],
        surgeries: []
      };

      const scenarios: WhatIfScenario[] = [
        {
          id: 'S1',
          name: '保守治疗',
          mainDiagnosis: { code: 'I21.0', name: '急性前壁心肌梗死', type: 'diagnosis' },
          surgeries: []
        }
      ];

      const results = await engine.runWhatIf({ patientCase, scenarios });
      const table = engine.formatAsTable(results);

      expect(table).toContain('What-if DRG 分组模拟结果');
      expect(table).toContain('方案ID');
      expect(table).toContain('方案名称');
      expect(table).toContain('S1');
      expect(table).toContain('保守治疗');
    });
  });

  describe('formatAsCsv', () => {
    it('should format results as CSV', async () => {
      const patientCase: PatientCase = {
        gender: 'M',
        age: 65,
        admissionType: 'emergency',
        mainDiagnosis: { code: 'I21.0', name: '急性前壁心肌梗死', type: 'diagnosis' },
        secondaryDiagnoses: [],
        surgeries: []
      };

      const scenarios: WhatIfScenario[] = [
        {
          id: 'S1',
          name: '保守治疗',
          mainDiagnosis: { code: 'I21.0', name: '急性前壁心肌梗死', type: 'diagnosis' },
          surgeries: []
        }
      ];

      const results = await engine.runWhatIf({ patientCase, scenarios });
      const csv = engine.formatAsCsv(results);

      expect(csv).toContain('方案ID,方案名称,主诊断编码');
      expect(csv).toContain('S1');
    });
  });

  describe('setCityCode', () => {
    it('should update city code', () => {
      engine.setCityCode('SYS');
      const cities = engine.getSupportedCities();
      expect(cities).toBeDefined();
    });
  });

  describe('getDrgGrouper', () => {
    it('should return the DRG grouper instance', () => {
      const grouper = engine.getDrgGrouper();
      expect(grouper).toBeDefined();
    });
  });
});