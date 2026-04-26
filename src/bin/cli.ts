/**
 * DRG 模拟器 CLI 主入口
 * 支持：输入患者信息、添加候选方案、运行模拟、查看结果、导出报告
 */

import * as readline from 'readline';
import * as fs from 'fs';
import * as path from 'path';
import chalk from 'chalk';
import ora from 'ora';
import { WhatIfEngine } from '../engines/WhatIfEngine';
import {
  PatientCase,
  WhatIfScenario,
  IcdCode,
  WhatIfResult,
  GradingResult
} from '../types';

const rl = readline.createInterface({
  input: process.stdin,
  output: process.stdout
});

function question(prompt: string): Promise<string> {
  return new Promise((resolve) => {
    rl.question(prompt, (answer) => {
      resolve(answer.trim());
    });
  });
}

class DrgSimulatorCLI {
  private engine: WhatIfEngine;
  private patientCase!: PatientCase;
  private scenarios: WhatIfScenario[] = [];
  private results: WhatIfResult[] = [];
  private cityCode: string = 'FZS';

  constructor() {
    this.engine = new WhatIfEngine({
      dataPath: path.join(__dirname, '../../data'),
      cityCode: this.cityCode
    });
  }

  async initialize(): Promise<void> {
    const spinner = ora('正在初始化 DRG 模拟引擎...').start();
    try {
      await this.engine.initialize(
        'adrg-rules-sample.csv',
        'drg-payment-standards-sample.csv'
      );
      spinner.succeed('DRG 模拟引擎初始化成功');
    } catch (error) {
      spinner.fail('初始化失败');
      console.error(chalk.red(`错误: ${error}`));
      throw error;
    }
  }

  async run(): Promise<void> {
    console.log(chalk.bold.cyan('\n=== DRG 实时分组模拟器 ==='));
    console.log(chalk.cyan('在医生工作站嵌入 What-if DRG 分组引擎\n'));

    // 显示支持的地市
    const cities = this.engine.getSupportedCities();
    console.log(chalk.gray(`支持的地市: ${cities.map(c => `${c.cityCode}(${c.cityName})`).join(', ')}\n`));

    // 选择地市
    await this.selectCity();

    // 输入患者信息
    await this.inputPatientInfo();

    // 添加候选方案
    await this.addScenarios();

    // 运行模拟
    await this.runSimulation();

    // 显示结果
    await this.displayResults();

    // 导出选项
    await this.handleExport();

    rl.close();
  }

  private async selectCity(): Promise<void> {
    const cities = this.engine.getSupportedCities();
    console.log(chalk.bold('\n【地市选择】'));
    for (let i = 0; i < cities.length; i++) {
      const marker = cities[i].cityCode === this.cityCode ? ' [当前]' : '';
      console.log(`  ${i + 1}. ${cities[i].cityName} (${cities[i].cityCode})${marker}`);
    }

    const answer = await question(chalk.gray('\n请选择地市 (直接回车使用默认 FZS): '));
    if (answer && answer !== '') {
      const idx = parseInt(answer, 10) - 1;
      if (idx >= 0 && idx < cities.length) {
        this.cityCode = cities[idx].cityCode;
        this.engine.setCityCode(this.cityCode);
      } else {
        console.log(chalk.yellow('无效选择，使用默认地市 FZS'));
      }
    }
    console.log(chalk.gray(`已选择地市: ${this.cityCode}\n`));
  }

  private async inputPatientInfo(): Promise<void> {
    console.log(chalk.bold('\n【输入患者信息】'));

    const genderAnswer = await question('性别 (M/F): ');
    const gender = genderAnswer.toUpperCase() === 'F' ? 'F' : 'M';

    const ageStr = await question('年龄: ');
    const age = parseInt(ageStr, 10) || 0;

    const admissionTypeAnswer = await question('入院类型 (1: 急诊, 2: 急迫, 3: 择期, 直接回车默认急诊): ');
    let admissionType: 'emergency' | 'urgent' | 'elective' = 'emergency';
    if (admissionTypeAnswer === '2') admissionType = 'urgent';
    else if (admissionTypeAnswer === '3') admissionType = 'elective';

    const mainDxCode = await question('主诊断 ICD-10 编码 (如 I63.0): ');
    const mainDxName = await question('主诊断名称 (如 脑梗死): ');

    const patientId = await question('患者ID (可选，直接回车跳过): ');

    // 输入其他诊断
    const secondaryDiagnoses: IcdCode[] = [];
    console.log(chalk.gray('\n其他诊断 (并发症/合并症，输入 done 结束):'));
    while (true) {
      const dxCode = await question(chalk.gray('  ICD-10 编码 (done 结束): '));
      if (dxCode.toLowerCase() === 'done') break;
      if (!dxCode) continue;
      const dxName = await question(chalk.gray('  诊断名称: '));
      secondaryDiagnoses.push({ code: dxCode, name: dxName || dxCode, type: 'diagnosis' });
    }

    // 输入手术操作
    const surgeries: IcdCode[] = [];
    console.log(chalk.gray('\n手术操作 (输入 done 结束):'));
    while (true) {
      const surgCode = await question(chalk.gray('  ICD-9-CM-3 编码 (如 00.5, done 结束): '));
      if (surgCode.toLowerCase() === 'done') break;
      if (!surgCode) continue;
      const surgName = await question(chalk.gray('  手术名称: '));
      surgeries.push({ code: surgCode, name: surgName || surgCode, type: 'surgery' });
    }

    this.patientCase = {
      patientId: patientId || undefined,
      gender,
      age,
      admissionType,
      mainDiagnosis: { code: mainDxCode, name: mainDxName || mainDxCode, type: 'diagnosis' },
      secondaryDiagnoses: secondaryDiagnoses.length > 0 ? secondaryDiagnoses : undefined,
      surgeries: surgeries.length > 0 ? surgeries : undefined
    };

    console.log(chalk.green('\n患者信息已录入'));
    this.printPatientSummary();
  }

  private printPatientSummary(): void {
    console.log(chalk.cyan('\n--- 患者摘要 ---'));
    console.log(`  性别: ${this.patientCase.gender === 'M' ? '男' : '女'}`);
    console.log(`  年龄: ${this.patientCase.age} 岁`);
    console.log(`  入院类型: ${{ emergency: '急诊', urgent: '急迫', elective: '择期' }[this.patientCase.admissionType]}`);
    console.log(`  主诊断: ${this.patientCase.mainDiagnosis.code} (${this.patientCase.mainDiagnosis.name})`);
    if (this.patientCase.secondaryDiagnoses && this.patientCase.secondaryDiagnoses.length > 0) {
      console.log(`  其他诊断: ${this.patientCase.secondaryDiagnoses.map(d => d.code).join(', ')}`);
    }
    if (this.patientCase.surgeries && this.patientCase.surgeries.length > 0) {
      console.log(`  手术操作: ${this.patientCase.surgeries.map(s => s.code).join(', ')}`);
    }
    console.log(chalk.cyan('----------------\n'));
  }

  private async addScenarios(): Promise<void> {
    console.log(chalk.bold('\n【添加候选方案】'));
    console.log(chalk.gray('输入不同的诊断+手术组合，比较 DRG 分组结果和支付额\n'));

    let scenarioId = 1;

    while (true) {
      const addMore = await question(chalk.gray('是否添加候选方案? (y/n，直接回车表示 y): '));
      if (addMore.toLowerCase() === 'n') break;

      console.log(chalk.cyan(`\n--- 方案 #${scenarioId} ---`));

      const name = await question('方案名称 (如 保守治疗/介入手术): ');

      const mainDxCode = await question('主诊断 ICD-10 编码: ');
      const mainDxName = await question('主诊断名称: ');

      // 输入手术操作
      const surgeries: IcdCode[] = [];
      console.log(chalk.gray('手术操作 (输入 done 结束):'));
      while (true) {
        const surgCode = await question(chalk.gray('  ICD-9-CM-3 编码 (done 结束): '));
        if (surgCode.toLowerCase() === 'done') break;
        if (!surgCode) continue;
        const surgName = await question(chalk.gray('  手术名称: '));
        surgeries.push({ code: surgCode, name: surgName || surgCode, type: 'surgery' });
      }

      // 输入其他诊断（可选）
      const secondaryDiagnoses: IcdCode[] = [];
      const addDx = await question(chalk.gray('是否添加其他诊断? (y/n): '));
      if (addDx.toLowerCase() === 'y') {
        while (true) {
          const dxCode = await question(chalk.gray('  ICD-10 编码 (done 结束): '));
          if (dxCode.toLowerCase() === 'done') break;
          if (!dxCode) continue;
          const dxName = await question(chalk.gray('  诊断名称: '));
          secondaryDiagnoses.push({ code: dxCode, name: dxName || dxCode, type: 'diagnosis' });
        }
      }

      this.scenarios.push({
        id: `S${scenarioId}`,
        name: name || `方案${scenarioId}`,
        mainDiagnosis: { code: mainDxCode, name: mainDxName || mainDxCode, type: 'diagnosis' },
        surgeries,
        secondaryDiagnoses: secondaryDiagnoses.length > 0 ? secondaryDiagnoses : undefined
      });

      scenarioId++;
    }

    if (this.scenarios.length === 0) {
      console.log(chalk.yellow('\n未添加任何方案，使用主诊断作为默认方案'));
      this.scenarios.push({
        id: 'S1',
        name: '默认方案',
        mainDiagnosis: this.patientCase.mainDiagnosis,
        surgeries: this.patientCase.surgeries || [],
        secondaryDiagnoses: this.patientCase.secondaryDiagnoses
      });
    }

    console.log(chalk.green(`\n已添加 ${this.scenarios.length} 个候选方案`));
  }

  private async runSimulation(): Promise<void> {
    console.log(chalk.bold('\n【运行模拟】'));

    const spinner = ora('正在执行 DRG 分组模拟...').start();

    try {
      this.results = await this.engine.runWhatIf({
        patientCase: this.patientCase,
        scenarios: this.scenarios
      });

      spinner.succeed(chalk.green(`模拟完成，共 ${this.results.length} 个方案`));
    } catch (error) {
      spinner.fail('模拟失败');
      console.error(chalk.red(`错误: ${error}`));
      throw error;
    }
  }

  private async displayResults(): Promise<void> {
    console.log(chalk.bold('\n【模拟结果】\n'));

    if (this.results.length === 0) {
      console.log(chalk.yellow('没有可显示的结果'));
      return;
    }

    // 按支付额排序
    const sortedResults = this.engine.sortResults(this.results, 'payment-asc');

    // 显示表格
    console.log(chalk.cyan('=' .repeat(100)));
    console.log(chalk.cyan.bold(
      `${'ID'.padEnd(6)}${'方案名称'.padEnd(16)}${'主诊断'.padEnd(14)}${'手术'.padEnd(12)}` +
      `${'ADRG'.padEnd(8)}${'DRG'.padEnd(10)}${'支付额'.padEnd(12)}${'组内排名'.padEnd(10)}说明`
    ));
    console.log(chalk.cyan('-').repeat(100));

    for (const result of sortedResults) {
      const adrgCode = result.gradingResult.adrg?.code || 'N/A';
      const drgCode = result.gradingResult.drg?.code || '-';
      const surgeryCodes = result.surgeries.length > 0
        ? result.surgeries.map(s => s.code).join(';')
        : '-';
      const paymentStr = result.estimatedPayment > 0
        ? `¥${result.estimatedPayment.toFixed(2)}`
        : '-';
      const rankStr = result.rankInGroup > 0
        ? `${result.rankInGroup}/${result.totalInGroup}`
        : '-';

      let status = '';
      if (result.savings && result.savings > 0) {
        status = chalk.green(`节省 ¥${result.savings.toFixed(2)}`);
      } else if (result.savings && result.savings < 0) {
        status = chalk.red(`多 ¥${Math.abs(result.savings).toFixed(2)}`);
      }

      console.log(
        `${result.scenarioId.padEnd(6)}` +
        `${result.scenarioName.padEnd(16)}` +
        `${result.mainDiagnosis.code.padEnd(14)}` +
        `${surgeryCodes.substring(0, 12).padEnd(12)}` +
        `${adrgCode.padEnd(8)}` +
        `${drgCode.padEnd(10)}` +
        `${paymentStr.padEnd(12)}` +
        `${rankStr.padEnd(10)}` +
        status
      );
    }

    console.log(chalk.cyan('='.repeat(100)));

    // 显示详细结果
    console.log(chalk.bold('\n【详细结果】\n'));
    for (const result of sortedResults) {
      this.printScenarioDetail(result);
    }
  }

  private printScenarioDetail(result: WhatIfResult): void {
    const adrg = result.gradingResult.adrg;
    const drg = result.gradingResult.drg;

    console.log(chalk.bold.cyan(`\n${'='.repeat(60)}`));
    console.log(chalk.bold.cyan(`${result.scenarioId}. ${result.scenarioName}`));
    console.log(chalk.cyan('='.repeat(60)));

    console.log(`  主诊断: ${result.mainDiagnosis.code} (${result.mainDiagnosis.name})`);

    if (result.surgeries.length > 0) {
      console.log(`  手术操作: ${result.surgeries.map(s => `${s.code}(${s.name})`).join(', ')}`);
    }

    if (adrg) {
      console.log(`  ADRG: ${adrg.code} - ${adrg.name} (${adrg.mdcCode})`);
    }

    if (drg) {
      console.log(`  DRG: ${drg.code} - ${drg.name}`);
    }

    if (result.estimatedPayment > 0) {
      console.log(chalk.green(`  预计支付额: ¥${result.estimatedPayment.toFixed(2)}`));
    }

    if (result.rankInGroup > 0) {
      console.log(`  组内排名: ${result.rankInGroup}/${result.totalInGroup}`);
    }

    if (result.savings && result.savings !== 0) {
      if (result.savings > 0) {
        console.log(chalk.green(`  节省: ¥${result.savings.toFixed(2)}`));
      } else {
        console.log(chalk.red(`  超支: ¥${Math.abs(result.savings).toFixed(2)}`));
      }
    }

    if (result.gradingResult.matchDetails && result.gradingResult.matchDetails.length > 0) {
      console.log(chalk.gray('\n  分组详情:'));
      for (const detail of result.gradingResult.matchDetails) {
        console.log(chalk.gray(`    - ${detail}`));
      }
    }

    if (result.gradingResult.errorMessage) {
      console.log(chalk.red(`  错误: ${result.gradingResult.errorMessage}`));
    }
  }

  private async handleExport(): Promise<void> {
    console.log(chalk.bold('\n【导出报告】'));

    const exportAnswer = await question(chalk.gray('是否导出结果报告? (y/n): '));
    if (exportAnswer.toLowerCase() !== 'y') {
      console.log(chalk.gray('跳过导出'));
      return;
    }

    const formatAnswer = await question(
      chalk.gray('导出格式 (1: CSV, 2: JSON，直接回车默认 CSV): ')
    );

    const dataDir = path.join(__dirname, '../../data');

    if (formatAnswer === '2') {
      // JSON 导出
      const jsonFile = path.join(dataDir, `drg-simulation-${Date.now()}.json`);
      const jsonContent = this.engine.formatAsJson(this.results);
      fs.writeFileSync(jsonFile, jsonContent, 'utf-8');
      console.log(chalk.green(`\n已导出 JSON 报告: ${jsonFile}`));
    } else {
      // CSV 导出
      const csvFile = path.join(dataDir, `drg-simulation-${Date.now()}.csv`);
      const csvContent = this.engine.formatAsCsv(this.results);
      fs.writeFileSync(csvFile, csvContent, 'utf-8');
      console.log(chalk.green(`\n已导出 CSV 报告: ${csvFile}`));
    }
  }
}

// 主入口
async function main() {
  try {
    const cli = new DrgSimulatorCLI();
    await cli.initialize();
    await cli.run();
    console.log(chalk.bold.cyan('\n感谢使用 DRG 实时分组模拟器!\n'));
  } catch (error) {
    console.error(chalk.red(`\n程序异常退出: ${error}`));
    process.exit(1);
  }
}

main();
