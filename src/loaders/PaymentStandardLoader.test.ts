/**
 * PaymentStandardLoader 单元测试
 */

import { PaymentStandardLoader } from './PaymentStandardLoader';

describe('PaymentStandardLoader', () => {
  const loader = new PaymentStandardLoader('./data');

  describe('loadFromCsv', () => {
    it('should load payment standards from CSV', async () => {
      const standards = await loader.loadFromCsv('drg-payment-standards-sample.csv');

      expect(standards.length).toBeGreaterThan(0);
      expect(standards[0]).toHaveProperty('drgCode');
      expect(standards[0]).toHaveProperty('cityCode');
      expect(standards[0]).toHaveProperty('basePayment');
    });

    it('should support multiple cities', async () => {
      await loader.loadFromCsv('drg-payment-standards-sample.csv');
      const cities = loader.getSupportedCities();

      expect(cities.length).toBeGreaterThanOrEqual(5);
      const cityCodes = cities.map(c => c.cityCode);
      expect(cityCodes).toContain('FZS');
      expect(cityCodes).toContain('XMS');
    });
  });

  describe('getStandard', () => {
    beforeEach(async () => {
      await loader.loadFromCsv('drg-payment-standards-sample.csv');
    });

    it('should get standard by DRG code and city', () => {
      const standard = loader.getStandard('AA1', 'FZS');

      expect(standard).toBeDefined();
      expect(standard?.drgCode).toBe('AA1');
      expect(standard?.cityCode).toBe('FZS');
      expect(standard?.basePayment).toBe(12500);
    });

    it('should return undefined for non-existent combination', () => {
      const standard = loader.getStandard('XX99', 'FZS');
      expect(standard).toBeUndefined();
    });
  });

  describe('getPayment', () => {
    beforeEach(async () => {
      await loader.loadFromCsv('drg-payment-standards-sample.csv');
    });

    it('should get base payment without adjustments', () => {
      const payment = loader.getPayment('AA2', 'FZS');
      expect(payment).toBe(9800);
    });

    it('should apply age adjustment for elderly patients', () => {
      // AA1 with age > 70 gets 10% extra: 12500 * 1.1 = 13750
      const payment = loader.getPayment('AA1', 'FZS', 75);
      expect(payment).toBe(13750);
    });

    it('should not apply age adjustment for young patients', () => {
      // AA1 with age <= 70 gets no extra: 12500
      const payment = loader.getPayment('AA1', 'FZS', 65);
      expect(payment).toBe(12500);
    });

    it('should apply gender adjustment for male patients', () => {
      // AA1 for male gets 5% extra: 12500 * 1.05 = 13125
      const payment = loader.getPayment('AA1', 'FZS', 60, 'M');
      expect(payment).toBe(13125);
    });

    it('should apply both age and gender adjustments', () => {
      // AA1 for male age 75: 12500 * 1.1 (age) * 1.05 (gender) = 14437.5
      const payment = loader.getPayment('AA1', 'FZS', 75, 'M');
      expect(payment).toBe(14437.5);
    });
  });

  describe('getStandardsByCity', () => {
    beforeEach(async () => {
      await loader.loadFromCsv('drg-payment-standards-sample.csv');
    });

    it('should get all standards for a city', () => {
      const fuzhouStandards = loader.getStandardsByCity('FZS');
      expect(fuzhouStandards.length).toBeGreaterThan(0);
      expect(fuzhouStandards.every(s => s.cityCode === 'FZS')).toBe(true);
    });
  });

  describe('getDrgCodes', () => {
    beforeEach(async () => {
      await loader.loadFromCsv('drg-payment-standards-sample.csv');
    });

    it('should get unique DRG codes', () => {
      const codes = loader.getDrgCodes();
      expect(codes.length).toBeGreaterThan(0);
      expect(codes).toContain('AA1');
      expect(codes).toContain('AB1');
    });
  });

  describe('validate', () => {
    it('should validate correct data', async () => {
      await loader.loadFromCsv('drg-payment-standards-sample.csv');
      const result = loader.validate();
      expect(result.valid).toBe(true);
      expect(result.errors).toHaveLength(0);
    });
  });
});
