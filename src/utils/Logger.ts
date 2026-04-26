/**
 * 日志系统
 * 记录模拟过程关键节点，便于回溯调试和审计
 */

export type LogLevel = 'DEBUG' | 'INFO' | 'WARN' | 'ERROR';

export interface LogEntry {
  timestamp: Date;
  level: LogLevel;
  message: string;
  context?: string;
}

export class Logger {
  private level: LogLevel;
  private logs: LogEntry[] = [];
  private static instance: Logger;

  private levelPriority: Record<LogLevel, number> = {
    'DEBUG': 0,
    'INFO': 1,
    'WARN': 2,
    'ERROR': 3
  };

  constructor(level: LogLevel = 'INFO') {
    this.level = level;
  }

  static getInstance(level?: LogLevel): Logger {
    if (!Logger.instance) {
      Logger.instance = new Logger(level);
    }
    return Logger.instance;
  }

  setLevel(level: LogLevel): void {
    this.level = level;
  }

  private shouldLog(level: LogLevel): boolean {
    return this.levelPriority[level] >= this.levelPriority[this.level];
  }

  private log(level: LogLevel, message: string, context?: string): void {
    if (!this.shouldLog(level)) return;

    const entry: LogEntry = {
      timestamp: new Date(),
      level,
      message,
      context
    };

    this.logs.push(entry);

    const prefix = `[${level}]`;
    const contextStr = context ? ` [${context}]` : '';
    const timestamp = entry.timestamp.toISOString();

    switch (level) {
      case 'DEBUG':
        console.debug(`${timestamp} ${prefix}${contextStr} ${message}`);
        break;
      case 'INFO':
        console.info(`${timestamp} ${prefix}${contextStr} ${message}`);
        break;
      case 'WARN':
        console.warn(`${timestamp} ${prefix}${contextStr} ${message}`);
        break;
      case 'ERROR':
        console.error(`${timestamp} ${prefix}${contextStr} ${message}`);
        break;
    }
  }

  debug(message: string, context?: string): void {
    this.log('DEBUG', message, context);
  }

  info(message: string, context?: string): void {
    this.log('INFO', message, context);
  }

  warn(message: string, context?: string): void {
    this.log('WARN', message, context);
  }

  error(message: string, context?: string): void {
    this.log('ERROR', message, context);
  }

  getLogs(): LogEntry[] {
    return [...this.logs];
  }

  clearLogs(): void {
    this.logs = [];
  }

  exportLogs(): string {
    return this.logs.map(entry => {
      const contextStr = entry.context ? ` [${entry.context}]` : '';
      return `${entry.timestamp.toISOString()} [${entry.level}]${contextStr} ${entry.message}`;
    }).join('\n');
  }
}

export default Logger;