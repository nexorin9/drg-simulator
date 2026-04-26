/**
 * 环境变量配置加载器
 * 支持通过 .env 文件配置数据文件路径、支付标准地市、日志级别、模拟模式
 */

export interface SimulatorConfig {
  dataPath: string;
  cityCode: string;
  logLevel: 'DEBUG' | 'INFO' | 'WARN' | 'ERROR';
  mode: 'mock' | 'production';
  mockMode: boolean;
}

export class ConfigLoader {
  private config: SimulatorConfig;
  private static instance: ConfigLoader;

  private defaultConfig: SimulatorConfig = {
    dataPath: './data',
    cityCode: 'FZS',
    logLevel: 'INFO',
    mode: 'production',
    mockMode: false
  };

  constructor() {
    this.config = { ...this.defaultConfig };
    this.loadFromEnv();
  }

  static getInstance(): ConfigLoader {
    if (!ConfigLoader.instance) {
      ConfigLoader.instance = new ConfigLoader();
    }
    return ConfigLoader.instance;
  }

  private loadFromEnv(): void {
    // DATA_PATH
    if (process.env.DATA_PATH) {
      this.config.dataPath = process.env.DATA_PATH;
    }

    // CITY_CODE
    if (process.env.CITY_CODE) {
      this.config.cityCode = process.env.CITY_CODE;
    }

    // LOG_LEVEL
    if (process.env.LOG_LEVEL) {
      const level = process.env.LOG_LEVEL.toUpperCase();
      if (['DEBUG', 'INFO', 'WARN', 'ERROR'].includes(level)) {
        this.config.logLevel = level as SimulatorConfig['logLevel'];
      }
    }

    // MODE
    if (process.env.MODE) {
      const mode = process.env.MODE.toLowerCase();
      if (mode === 'mock' || mode === 'production') {
        this.config.mode = mode as SimulatorConfig['mode'];
      }
    }

    // MOCK_MODE (backwards compatibility)
    if (process.env.MOCK_MODE) {
      this.config.mockMode = process.env.MOCK_MODE === 'true';
    }
  }

  get(key: keyof SimulatorConfig): string | boolean {
    return this.config[key];
  }

  getAll(): SimulatorConfig {
    return { ...this.config };
  }

  set(key: keyof SimulatorConfig, value: string | boolean): void {
    this.config[key] = value as never;
  }

  reset(): void {
    this.config = { ...this.defaultConfig };
  }
}

export default ConfigLoader;