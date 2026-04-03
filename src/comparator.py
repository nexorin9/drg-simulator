"""多诊断组合对比分析器

支持同时输入多个诊断组合，对比各自的 DRG 分组结果和收入差异。
"""

from typing import Optional

from .engine import DRGEngine, GroupResult


class CompareResult:
    """对比结果数据类"""

    def __init__(
        self,
        results: list[GroupResult],
        differences: list[dict],
        income_diff: Optional[float] = None,
        drg_diff: bool = False,
    ):
        """初始化对比结果

        Args:
            results: 多个分组结果列表
            differences: 差异分析列表
            income_diff: 收入最大差异
            drg_diff: 是否有 DRG 编码差异
        """
        self.results = results
        self.differences = differences
        self.income_diff = income_diff
        self.drg_diff = drg_diff

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "results": [r.to_dict() for r in self.results],
            "differences": self.differences,
            "income_diff": self.income_diff,
            "drg_diff": self.drg_diff,
        }


class DifferenceItem:
    """差异项数据类"""

    def __init__(
        self,
        field: str,
        values: list,
        impact: str,
        description: str,
    ):
        """初始化差异项

        Args:
            field: 差异字段名
            values: 差异值列表
            impact: 影响描述
            description: 差异描述
        """
        self.field = field
        self.values = values
        self.impact = impact
        self.description = description

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "field": self.field,
            "values": self.values,
            "impact": self.impact,
            "description": self.description,
        }


class Comparator:
    """多诊断组合对比分析器

    支持同时输入多个诊断组合，对比各自的 DRG 分组结果和收入差异。
    """

    def __init__(self, engine: Optional[DRGEngine] = None):
        """初始化对比器

        Args:
            engine: DRG 引擎实例，如果为 None 则创建新实例
        """
        if engine is None:
            self.engine = DRGEngine()
        else:
            self.engine = engine

    def compare(
        self,
        combinations: list[dict],
    ) -> CompareResult:
        """对比多个诊断组合

        Args:
            combinations: 诊断组合列表，每个元素格式为：
                {
                    "main_diagnosis": {"code": "I21.0", "name": "急性前壁心肌梗死"},
                    "secondary_diagnoses": [{"code": "I10", "name": "原发性高血压"}, ...],
                    "procedures": [{"code": "36.06", "name": "支架植入术"}, ...]
                }

        Returns:
            CompareResult 对比结果
        """
        # 执行每个组合的分组
        results = []
        for combo in combinations:
            main_diag = combo.get("main_diagnosis", {})
            secondary_diag = combo.get("secondary_diagnoses", [])
            procedures = combo.get("procedures", [])

            result = self.engine.group(main_diag, secondary_diag, procedures)
            results.append(result)

        # 分析差异
        differences = self.generate_diff_report(results)

        # 计算收入差异
        income_diff = self._calculate_income_diff(results)

        # 检查 DRG 是否有差异
        drg_diff = self._check_drg_diff(results)

        return CompareResult(
            results=results,
            differences=differences,
            income_diff=income_diff,
            drg_diff=drg_diff,
        )

    def generate_diff_report(self, results: list[GroupResult]) -> list[dict]:
        """生成差异分析报告

        Args:
            results: 分组结果列表

        Returns:
            差异分析列表
        """
        differences = []

        if len(results) < 2:
            return differences

        # 检查 MDC 差异
        mdc_codes = [r.mdc_code for r in results if r.success]
        if len(set(mdc_codes)) > 1:
            differences.append(
                DifferenceItem(
                    field="mdc_code",
                    values=mdc_codes,
                    impact="主诊断分类发生变化",
                    description=f"主诊断分类从 {mdc_codes[0]} 变为 {mdc_codes[1]}",
                ).to_dict()
            )

        # 检查 ADRG 差异
        adrg_codes = [r.adrg_code for r in results if r.success]
        if len(set(adrg_codes)) > 1:
            adrg_names = [r.adrg_name for r in results if r.success]
            differences.append(
                DifferenceItem(
                    field="adrg_code",
                    values=adrg_codes,
                    impact="ADRG 分组发生变化",
                    description=f"ADRG 分组从 {adrg_codes[0]}({adrg_names[0]}) 变为 {adrg_codes[1]}({adrg_names[1]})",
                ).to_dict()
            )

        # 检查 DRG 差异
        drg_codes = [r.drg_code for r in results if r.success]
        if len(set(drg_codes)) > 1:
            drg_names = [r.drg_name for r in results if r.success]
            differences.append(
                DifferenceItem(
                    field="drg_code",
                    values=drg_codes,
                    impact="DRG 分组发生变化",
                    description=f"DRG 分组从 {drg_codes[0]}({drg_names[0]}) 变为 {drg_codes[1]}({drg_names[1]})",
                ).to_dict()
            )

        # 检查权重差异
        weights = [r.weight for r in results if r.success and r.weight is not None]
        if len(set(weights)) > 1:
            diff = max(weights) - min(weights)
            diff_pct = (diff / min(weights) * 100) if min(weights) > 0 else 0
            differences.append(
                DifferenceItem(
                    field="weight",
                    values=weights,
                    impact=f"权重差异 {diff:.2f} ({diff_pct:.1f}%)",
                    description=f"DRG 权重从 {weights[0]:.2f} 变为 {weights[1]:.2f}",
                ).to_dict()
            )

        # 检查收入差异
        incomes = [r.estimated_income for r in results if r.success and r.estimated_income is not None]
        if len(set(incomes)) > 1:
            diff = max(incomes) - min(incomes)
            diff_pct = (diff / min(incomes) * 100) if min(incomes) > 0 else 0
            differences.append(
                DifferenceItem(
                    field="estimated_income",
                    values=incomes,
                    impact=f"预估收入差异 ¥{diff:,.2f} ({diff_pct:.1f}%)",
                    description=f"预估收入从 ¥{incomes[0]:,.2f} 变为 ¥{incomes[1]:,.2f}",
                ).to_dict()
            )

        # 检查分层差异
        tiers = [r.tier for r in results if r.success and r.tier is not None]
        if len(set(tiers)) > 1:
            tier_names = {"A": "严重并发症", "B": "并发症", "C": "无并发症"}
            tier_display = [f"{t}({tier_names.get(t, '')})" for t in tiers]
            differences.append(
                DifferenceItem(
                    field="tier",
                    values=tiers,
                    impact="CC/MCC 分层发生变化",
                    description=f"分组层级从 {tier_display[0]} 变为 {tier_display[1]}",
                ).to_dict()
            )

        # 检查 CC/MCC 差异
        cc_mcc_diffs = self._analyze_cc_mcc_differences(results)
        differences.extend(cc_mcc_diffs)

        return differences

    def highlight_differences(
        self,
        results: list[GroupResult],
    ) -> list[dict]:
        """标记哪些次诊断导致分组不同

        通过对比成功分组的组合，找出导致分组差异的次诊断。

        Args:
            results: 分组结果列表

        Returns:
            导致差异的次诊断列表
        """
        highlighted = []

        if len(results) < 2:
            return highlighted

        # 获取成功分组的结果
        successful = [r for r in results if r.success]
        if len(successful) < 2:
            return highlighted

        # 找出 DRG 编码不同的组合对
        drg_codes = [r.drg_code for r in successful]
        if len(set(drg_codes)) <= 1:
            return highlighted

        # 对比相邻组合的 CC/MCC 详情
        for i in range(len(successful) - 1):
            r1, r2 = successful[i], successful[i + 1]

            # 如果 DRG 不同，分析 CC/MCC 差异
            if r1.drg_code != r2.drg_code:
                diff = self._find_causing_diagnoses(r1, r2)
                highlighted.extend(diff)

        return highlighted

    def _find_causing_diagnoses(
        self,
        result1: GroupResult,
        result2: GroupResult,
    ) -> list[dict]:
        """找出导致两个分组结果不同的次诊断

        Args:
            result1: 分组结果 1
            result2: 分组结果 2

        Returns:
            导致差异的诊断列表
        """
        causing = []

        # 获取两组的 CC/MCC 判断
        judgments1 = {j.code: j for j in result1.cc_mcc_detail}
        judgments2 = {j.code: j for j in result2.cc_mcc_detail}

        # 合并所有诊断编码
        all_codes = set(judgments1.keys()) | set(judgments2.keys())

        for code in all_codes:
            j1 = judgments1.get(code)
            j2 = judgments2.get(code)

            # 如果判断结果不同
            if j1 and j2 and j1.judgment != j2.judgment:
                causing.append({
                    "code": code,
                    "name": j1.name if j1 else (j2.name if j2 else code),
                    "judgment1": j1.judgment,
                    "judgment2": j2.judgment,
                    "description": f"诊断 {code} 的 CC/MCC 判断从 {j1.judgment} 变为 {j2.judgment}",
                })
            # 如果只在其中一个组合中存在
            elif (j1 is None and j2 is not None) or (j1 is not None and j2 is None):
                diag = j1 if j1 else j2
                causing.append({
                    "code": code,
                    "name": diag.name if diag else code,
                    "judgment1": j1.judgment if j1 else "None",
                    "judgment2": j2.judgment if j2 else "None",
                    "description": f"诊断 {code} {'被添加' if j2 else '被移除'}，导致分组变化",
                })

        return causing

    def _calculate_income_diff(self, results: list[GroupResult]) -> Optional[float]:
        """计算收入最大差异

        Args:
            results: 分组结果列表

        Returns:
            收入最大差异
        """
        incomes = [r.estimated_income for r in results if r.success and r.estimated_income is not None]
        if len(incomes) < 2:
            return None
        return max(incomes) - min(incomes)

    def _check_drg_diff(self, results: list[GroupResult]) -> bool:
        """检查 DRG 是否有差异

        Args:
            results: 分组结果列表

        Returns:
            是否有 DRG 差异
        """
        drg_codes = [r.drg_code for r in results if r.success and r.drg_code is not None]
        return len(set(drg_codes)) > 1

    def _analyze_cc_mcc_differences(self, results: list[GroupResult]) -> list[dict]:
        """分析 CC/MCC 判断差异

        Args:
            results: 分组结果列表

        Returns:
            CC/MCC 差异列表
        """
        differences = []

        if len(results) < 2:
            return differences

        # 对比相邻结果
        for i in range(len(results) - 1):
            r1, r2 = results[i], results[i + 1]

            if not r1.success or not r2.success:
                continue

            # 对比 MCC 数量
            mcc1 = sum(1 for j in r1.cc_mcc_detail if j.judgment == "MCC")
            mcc2 = sum(1 for j in r2.cc_mcc_detail if j.judgment == "MCC")
            if mcc1 != mcc2:
                differences.append(
                    DifferenceItem(
                        field="mcc_count",
                        values=[mcc1, mcc2],
                        impact=f"MCC 数量从 {mcc1} 变为 {mcc2}",
                        description=f"MCC（主要并发症）数量变化影响分组",
                    ).to_dict()
                )

            # 对比 CC 数量
            cc1 = sum(1 for j in r1.cc_mcc_detail if j.judgment == "CC")
            cc2 = sum(1 for j in r2.cc_mcc_detail if j.judgment == "CC")
            if cc1 != cc2:
                differences.append(
                    DifferenceItem(
                        field="cc_count",
                        values=[cc1, cc2],
                        impact=f"CC 数量从 {cc1} 变为 {cc2}",
                        description=f"CC（并发症）数量变化影响分组",
                    ).to_dict()
                )

        return differences

    def format_comparison(
        self,
        compare_result: CompareResult,
        format_type: str = "console",
    ) -> str:
        """格式化对比结果

        Args:
            compare_result: 对比结果
            format_type: 输出格式 - "json", "markdown"

        Returns:
            格式化后的字符串
        """
        if format_type == "json":
            import json
            return json.dumps(compare_result.to_dict(), indent=2, ensure_ascii=False)
        elif format_type == "markdown":
            return self._format_markdown(compare_result)
        else:
            return self._format_console(compare_result)

    def _format_markdown(self, compare_result: CompareResult) -> str:
        """格式化为 Markdown

        Args:
            compare_result: 对比结果

        Returns:
            Markdown 格式字符串
        """
        md_lines = ["# DRG 组合对比报告\n"]

        # 差异摘要
        if compare_result.differences:
            md_lines.append("## 差异摘要\n")
            for diff in compare_result.differences:
                md_lines.append(f"- **{diff['impact']}**: {diff['description']}")
            md_lines.append("")

        # 收入差异
        if compare_result.income_diff is not None:
            md_lines.append(f"**收入最大差异**: ¥{compare_result.income_diff:,.2f}\n")

        # 各组合详情
        for i, result in enumerate(compare_result.results, 1):
            md_lines.append(f"## 组合 {i}\n")

            if not result.success:
                md_lines.append(f"分组失败: {result.error_message}\n")
                continue

            tier_names = {"A": "严重并发症", "B": "并发症", "C": "无并发症"}

            md_lines.append(f"- MDC: {result.mdc_code} - {result.mdc_name}")
            md_lines.append(f"- ADRG: {result.adrg_code} - {result.adrg_name}")
            md_lines.append(f"- DRG: {result.drg_code} - {result.drg_name}")
            md_lines.append(f"- 权重: {result.weight:.2f}")
            md_lines.append(f"- 费率: ¥{result.rate:,.2f}")
            md_lines.append(f"- 预估收入: ¥{result.estimated_income:,.2f}")
            md_lines.append(f"- 分层: {result.tier}({tier_names.get(result.tier, '')})")
            md_lines.append("")

        # 导致差异的诊断
        if compare_result.drg_diff:
            highlighted = self.highlight_differences(compare_result.results)
            if highlighted:
                md_lines.append("## 导致差异的诊断\n")
                md_lines.append("| 诊断编码 | 诊断名称 | 原判断 | 新判断 | 说明 |")
                md_lines.append("| --- | --- | --- | --- | --- |")
                for h in highlighted:
                    md_lines.append(
                        f"| {h['code']} | {h['name']} | {h['judgment1']} | {h['judgment2']} | {h['description']} |"
                    )
                md_lines.append("")

        return "\n".join(md_lines)

    def _format_console(self, compare_result: CompareResult) -> str:
        """格式化为控制台输出

        Args:
            compare_result: 对比结果

        Returns:
            格式化字符串
        """
        from rich.console import Console
        from rich.table import Table
        from rich.panel import Panel
        from rich.text import Text

        console = Console()
        output = []

        # 差异摘要面板
        if compare_result.differences:
            diff_text = Text()
            for diff in compare_result.differences:
                diff_text.append(f"• {diff['impact']}\n", style="cyan")
                diff_text.append(f"  {diff['description']}\n\n", style="dim")

            output.append(str(Panel(diff_text, title="差异摘要", border_style="yellow")))

        # 收入差异
        if compare_result.income_diff is not None:
            income_text = f"收入最大差异: ¥{compare_result.income_diff:,.2f}"
            output.append(str(Panel(income_text, title="收入差异", border_style="green")))

        # 结果表格
        table = Table(title="组合对比", show_header=True)
        table.add_column("组合", style="cyan")
        table.add_column("DRG", style="green")
        table.add_column("DRG 名称", style="white")
        table.add_column("权重", style="yellow")
        table.add_column("预估收入", style="magenta")

        for i, result in enumerate(compare_result.results, 1):
            if result.success:
                table.add_row(
                    str(i),
                    result.drg_code or "-",
                    result.drg_name or "-",
                    f"{result.weight:.2f}" if result.weight else "-",
                    f"¥{result.estimated_income:,.2f}" if result.estimated_income else "-",
                )
            else:
                table.add_row(str(i), "失败", result.error_message or "-", "-", "-")

        output.append(str(table))

        # 导致差异的诊断
        if compare_result.drg_diff:
            highlighted = self.highlight_differences(compare_result.results)
            if highlighted:
                cc_table = Table(title="导致差异的诊断", show_header=True)
                cc_table.add_column("诊断编码", style="cyan")
                cc_table.add_column("诊断名称", style="white")
                cc_table.add_column("原判断", style="yellow")
                cc_table.add_column("新判断", style="red")

                for h in highlighted:
                    cc_table.add_row(
                        h["code"],
                        h["name"],
                        h["judgment1"],
                        h["judgment2"],
                    )
                output.append(str(cc_table))

        return "\n".join(output)
