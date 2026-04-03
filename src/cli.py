"""CLI 命令行工具

使用 typer 框架构建 DRG 模拟器的命令行界面。
"""

import json
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

# 版本号
__version__ = "0.1.0"

# 创建 typer 应用
app = typer.Typer(
    name="drg-simulator",
    help="DRG诊断选择实时分组模拟器 - 帮助临床医生模拟DRG分组结果和医保收入差异",
    add_completion=False,
)

# Rich 控制台
console = Console()


def version_callback(version: Optional[bool] = typer.Option(None, "--version", "-v", help="显示版本号")) -> None:
    """显示版本号"""
    if version is not None:
        typer.echo(f"drg-simulator version: {__version__}")
        raise typer.Exit()


@app.callback(invoke_without_command=True, no_args_is_help=True)
def main(
    ctx: typer.Context,
    version: Optional[bool] = typer.Option(None, "--version", "-v", help="显示版本号"),
) -> None:
    """DRG诊断选择实时分组模拟器

    帮助临床医生在填写诊断时，实时模拟不同主次诊断组合的DRG分组结果和医保收入差异。
    基于CN-DRG/CHS-DRG规则，支持诊断组合对比，输出分组结果、权重和预估收入。
    """
    # 显示版本
    if version is not None:
        typer.echo(f"drg-simulator version: {__version__}")
        raise typer.Exit()

    # 如果没有子命令，显示帮助
    if ctx.invoked_subcommand is None:
        typer.echo(ctx.get_help())
        raise typer.Exit()


# 延迟导入，避免循环依赖
def init_engine() -> "DRGEngine":
    """初始化 DRG 引擎"""
    from .engine import DRGEngine
    return DRGEngine()


def init_rule_loader() -> "RuleLoader":
    """初始化规则加载器"""
    from .rules_loader import RuleLoader
    return RuleLoader()


# --------------------------------------------------------------------
# 子命令：list-mdcs - 列出所有 MDC
# --------------------------------------------------------------------
@app.command("list-mdcs")
def list_mdcs(
    json_output: bool = typer.Option(False, "--json", help="以 JSON 格式输出"),
) -> None:
    """列出所有 MDC 分类"""
    rule_loader = init_rule_loader()
    mdcs = rule_loader.get_all_mdcs()

    if json_output:
        output = [{"code": mdc.get("code"), "name": mdc.get("name")} for mdc in mdcs]
        typer.echo(json.dumps(output, ensure_ascii=False, indent=2))
        return

    table = Table(title="MDC 分类列表", show_header=True, header_style="bold cyan")
    table.add_column("编码", style="cyan", width=10)
    table.add_column("名称", style="white", width=40)

    for mdc in mdcs:
        table.add_row(mdc.get("code", ""), mdc.get("name", ""))

    console.print(table)


# --------------------------------------------------------------------
# 子命令：list-adrgs - 列出指定 MDC 下的 ADRG
# --------------------------------------------------------------------
@app.command("list-adrgs")
def list_adrgs(
    mdc: str = typer.Option(..., "--mdc", help="MDC 编码，如 MDC01"),
    json_output: bool = typer.Option(False, "--json", help="以 JSON 格式输出"),
) -> None:
    """列出指定 MDC 下的所有 ADRG"""
    rule_loader = init_rule_loader()

    # 规范化 MDC 编码
    mdc_code = mdc.strip().upper()
    if not mdc_code.startswith("MDC"):
        mdc_code = f"MDC{mdc_code.zfill(2)}"

    adrgs = rule_loader.get_adrgs_for_mdc(mdc_code)

    if not adrgs:
        typer.echo(f"[yellow]警告：MDC {mdc_code} 下未找到 ADRG[/yellow]")
        return

    if json_output:
        output = [{"code": adrg.get("code"), "name": adrg.get("name")} for adrg in adrgs]
        typer.echo(json.dumps(output, ensure_ascii=False, indent=2))
        return

    # 获取 MDC 名称
    mdc_info = rule_loader.get_mdc_by_code(mdc_code)
    mdc_name = mdc_info.get("name", "") if mdc_info else ""

    table = Table(
        title=f"ADRG 列表 - {mdc_code} {mdc_name}",
        show_header=True,
        header_style="bold cyan",
    )
    table.add_column("编码", style="cyan", width=10)
    table.add_column("名称", style="white", width=40)

    for adrg in adrgs:
        table.add_row(adrg.get("code", ""), adrg.get("name", ""))

    console.print(table)


# --------------------------------------------------------------------
# 子命令：list-drgs - 列出指定 ADRG 下的 DRG
# --------------------------------------------------------------------
@app.command("list-drgs")
def list_drgs(
    adrg: str = typer.Option(..., "--adrg", help="ADRG 编码，如 ES31"),
    json_output: bool = typer.Option(False, "--json", help="以 JSON 格式输出"),
) -> None:
    """列出指定 ADRG 下的所有 DRG"""
    rule_loader = init_rule_loader()

    # 规范化 ADRG 编码
    adrg_code = adrg.strip().upper()

    drgs = rule_loader.get_drgs_for_adrg(adrg_code)

    if not drgs:
        typer.echo(f"[yellow]警告：ADRG {adrg_code} 下未找到 DRG[/yellow]")
        return

    if json_output:
        output = [
            {
                "code": drg.get("code"),
                "name": drg.get("name"),
                "weight": drg.get("weight"),
            }
            for drg in drgs
        ]
        typer.echo(json.dumps(output, ensure_ascii=False, indent=2))
        return

    # 获取 ADRG 名称
    adrg_info = rule_loader.get_adrg_by_code(adrg_code)
    adrg_name = adrg_info.get("name", "") if adrg_info else ""

    table = Table(
        title=f"DRG 列表 - {adrg_code} {adrg_name}",
        show_header=True,
        header_style="bold cyan",
    )
    table.add_column("编码", style="cyan", width=10)
    table.add_column("名称", style="white", width=35)
    table.add_column("权重", style="green", width=10)

    for drg in drgs:
        table.add_row(
            drg.get("code", ""),
            drg.get("name", ""),
            f"{drg.get('weight', 0):.2f}",
        )

    console.print(table)


# --------------------------------------------------------------------
# 子命令：search - 搜索诊断或手术
# --------------------------------------------------------------------
@app.command("search")
def search(
    query: str = typer.Option(..., "--query", "-q", help="搜索关键词"),
    search_type: str = typer.Option(
        "diagnosis",
        "--type",
        "-t",
        help="搜索类型: diagnosis 或 procedure",
    ),
    json_output: bool = typer.Option(False, "--json", help="以 JSON 格式输出"),
) -> None:
    """搜索诊断或手术操作

    支持按编码或名称搜索。
    """
    search_type = search_type.lower()
    if search_type not in ("diagnosis", "procedure"):
        typer.echo("[red]错误：--type 必须是 diagnosis 或 procedure[/red]")
        raise typer.Exit(code=1)

    if search_type == "diagnosis":
        from .diagnosis_matcher import DiagnosisMatcher

        matcher = DiagnosisMatcher()
        results = matcher.get_diagnosis_suggestions(query, limit=20)

        if json_output:
            typer.echo(json.dumps(results, ensure_ascii=False, indent=2))
            return

        if not results:
            typer.echo("[yellow]未找到匹配的诊断[/yellow]")
            return

        table = Table(
            title=f"诊断搜索结果 - {query}",
            show_header=True,
            header_style="bold cyan",
        )
        table.add_column("ICD-10", style="cyan", width=12)
        table.add_column("诊断名称", style="white", width=30)
        table.add_column("MDC", style="yellow", width=10)
        table.add_column("ADRG", style="magenta", width=10)

        for diag in results:
            table.add_row(
                diag.get("code", ""),
                diag.get("name", ""),
                diag.get("mdc_code", ""),
                diag.get("adrg_code", ""),
            )

        console.print(table)

    else:  # procedure
        from .procedure_matcher import ProcedureMatcher

        matcher = ProcedureMatcher()
        results = matcher.get_procedure_suggestions(query, limit=20)

        if json_output:
            typer.echo(json.dumps(results, ensure_ascii=False, indent=2))
            return

        if not results:
            typer.echo("[yellow]未找到匹配的手术操作[/yellow]")
            return

        table = Table(
            title=f"手术操作搜索结果 - {query}",
            show_header=True,
            header_style="bold cyan",
        )
        table.add_column("ICD-9-CM-3", style="cyan", width=12)
        table.add_column("手术名称", style="white", width=30)
        table.add_column("对应 ADRG", style="magenta", width=20)

        for proc in results:
            adrg_codes = ", ".join(proc.get("adrg_codes", []))
            table.add_row(
                proc.get("code", ""),
                proc.get("name", ""),
                adrg_codes,
            )

        console.print(table)


# --------------------------------------------------------------------
# 子命令：simulate - 执行 DRG 分组模拟
# --------------------------------------------------------------------
@app.command("simulate")
def simulate(
    main_diag: str = typer.Option(..., "--main", help="主诊断编码，如 I21.0"),
    secondary_diags: str = typer.Option(
        "",
        "--secondary",
        "-s",
        help="次诊断编码列表，逗号分隔，如 I10,E11.9",
    ),
    procedures: str = typer.Option(
        "",
        "--procedure",
        "-p",
        help="手术操作编码列表，逗号分隔，如 36.06,36.07",
    ),
    json_output: bool = typer.Option(False, "--json", help="以 JSON 格式输出"),
) -> None:
    """执行 DRG 分组模拟

    根据主诊断、次诊断和手术操作执行 DRG 分组，返回分组结果和预估收入。
    """
    # 解析主诊断
    main_diagnosis_code = main_diag.strip()
    if not main_diagnosis_code:
        typer.echo("[red]错误：主诊断编码不能为空[/red]")
        raise typer.Exit(code=1)

    # 解析次诊断列表
    secondary_diagnoses = []
    if secondary_diags:
        for code in secondary_diags.split(","):
            code = code.strip()
            if code:
                secondary_diagnoses.append({"code": code})

    # 解析手术操作列表
    procedure_list = []
    if procedures:
        for code in procedures.split(","):
            code = code.strip()
            if code:
                procedure_list.append({"code": code})

    # 初始化引擎
    engine = init_engine()

    # 执行分组
    main_diagnosis = {"code": main_diagnosis_code}
    result = engine.group(main_diagnosis, secondary_diagnoses, procedure_list)

    # 输出结果
    if json_output:
        from .result_formatter import ResultFormatter

        formatter = ResultFormatter(result)
        typer.echo(formatter.to_json())
        return

    from .result_formatter import ResultFormatter

    formatter = ResultFormatter(result)
    formatter.to_console_table(console)


# --------------------------------------------------------------------
# 子命令：compare - 对比多个诊断组合
# --------------------------------------------------------------------
@app.command("compare")
def compare(
    combos: str = typer.Option(
        ...,
        "--combo",
        "-c",
        help="诊断组合，格式：主诊断[,次诊断1,次诊断2...][;手术1,手术2...]，多个组合用 | 分隔，如 'I21.0,I10;36.06|I21.0,I10,E11.9'",
    ),
    json_output: bool = typer.Option(False, "--json", help="以 JSON 格式输出"),
) -> None:
    """对比多个诊断组合的 DRG 分组结果

    帮助医生对比不同诊断组合的分组差异和收入变化。

    示例：
        drg-sim compare -c "I21.0;I10|I21.0;I10,E11.9"
        drg-sim compare -c "I21.0;I10;36.06|I21.0;I10;36.07"
    """
    from .comparator import Comparator
    from .result_formatter import ResultFormatter

    # 解析组合
    try:
        combinations = _parse_combos(combos)
    except ValueError as e:
        typer.echo(f"[red]错误：{e}[/red]")
        raise typer.Exit(code=1)

    if len(combinations) < 2:
        typer.echo("[yellow]警告：对比至少需要 2 个组合[/yellow]")
        return

    # 执行对比
    comparator = Comparator()
    compare_result = comparator.compare(combinations)

    # 输出结果
    if json_output:
        typer.echo(comparator.format_comparison(compare_result, format_type="json"))
        return

    # Rich 美化输出
    _print_compare_result(compare_result, comparator, console)


def _parse_combos(combos_str: str) -> list[dict]:
    """解析组合字符串

    Args:
        combos_str: 组合字符串，格式：主诊断[,次诊断1,次诊断2...][;手术1,手术2...]

    Returns:
        组合列表

    Raises:
        ValueError: 解析错误

    Note:
        分号后如果代码以字母开头则视为次诊断，以数字开头则视为手术。
        例如：
        - I21.0;I10 → 主诊断I21.0，次诊断I10
        - I21.0;36.06 → 主诊断I21.0，手术36.06
        - I21.0;I10,E11.9 → 主诊断I21.0，次诊断I10和E11.9
        - I21.0;;36.06 → 主诊断I21.0，手术36.06（连续分号表示空次诊断）
    """
    combinations = []

    # 多个组合用 | 分隔
    combo_parts = combos_str.split("|")
    if not combo_parts:
        raise ValueError("组合格式错误")

    for i, part in enumerate(combo_parts):
        part = part.strip()
        if not part:
            raise ValueError(f"组合 {i + 1} 为空")

        # 按分号分割，取第一段（诊断部分）和最后一段（手术/次诊断部分）
        # 这样可以处理连续分号的情况，如 I21.0;;36.06
        segments = [s.strip() for s in part.split(";")]

        # 第一段是诊断部分
        diag_part = segments[0]
        diag_codes = [d.strip() for d in diag_part.split(",") if d.strip()]
        if not diag_codes:
            raise ValueError(f"组合 {i + 1} 缺少主诊断")

        main_diagnosis = {"code": diag_codes[0]}
        secondary_diagnoses = [{"code": code} for code in diag_codes[1:]]
        procedures = []

        # 最后一段是手术/次诊断部分（如果有的话）
        if len(segments) > 1:
            after_part = segments[-1]  # 取最后一个非空段
            after_codes = [c.strip() for c in after_part.split(",") if c.strip()]

            if after_codes:
                first_code = after_codes[0]
                if first_code and first_code[0].isalpha():
                    # 字母开头 → 次诊断
                    secondary_diagnoses.extend([{"code": code} for code in after_codes])
                else:
                    # 数字开头 → 手术
                    procedures = [{"code": code} for code in after_codes]

        combinations.append({
            "main_diagnosis": main_diagnosis,
            "secondary_diagnoses": secondary_diagnoses,
            "procedures": procedures,
        })

    return combinations


def _print_compare_result(compare_result: "CompareResult", comparator: "Comparator", console: "Console") -> None:
    """使用 rich 美化输出对比结果

    Args:
        compare_result: 对比结果
        console: Rich 控制台
    """
    from rich.panel import Panel
    from rich.table import Table
    from rich.text import Text

    # 差异摘要面板
    if compare_result.differences:
        diff_text = Text()
        for diff in compare_result.differences:
            impact = diff.get("impact", "")
            desc = diff.get("description", "")
            diff_text.append(f"• {impact}\n", style="bold yellow")
            diff_text.append(f"  {desc}\n\n", style="dim")

        console.print(Panel(
            diff_text,
            title="[bold]差异摘要[/bold]",
            border_style="yellow",
            padding=(1, 1),
        ))

    # 收入差异
    if compare_result.income_diff is not None and compare_result.income_diff > 0:
        income_text = Text()
        income_text.append(f"收入最大差异: ", style="bold")
        income_text.append(f"¥{compare_result.income_diff:,.2f}", style="bold green")
        console.print(Panel(
            income_text,
            title="[bold]收入差异[/bold]",
            border_style="green",
            padding=(1, 1),
        ))

    # 结果对比表格
    table = Table(
        title="[bold]DRG 组合对比[/bold]",
        show_header=True,
        header_style="bold cyan",
        border_style="cyan",
        pad_edge=False,
        box=None,
    )
    table.add_column("组合", style="cyan", justify="center", width=6)
    table.add_column("DRG", style="green", justify="center", width=8)
    table.add_column("DRG 名称", style="white", width=25)
    table.add_column("权重", style="yellow", justify="right", width=8)
    table.add_column("预估收入", style="magenta", justify="right", width=12)
    table.add_column("分层", style="red", justify="center", width=12)

    tier_names = {"A": "严重并发症", "B": "并发症", "C": "无并发症"}

    for i, result in enumerate(compare_result.results, 1):
        if result.success:
            table.add_row(
                str(i),
                result.drg_code or "-",
                result.drg_name or "-",
                f"{result.weight:.2f}" if result.weight else "-",
                f"¥{result.estimated_income:,.0f}" if result.estimated_income else "-",
                f"{result.tier}({tier_names.get(result.tier, '')})" if result.tier else "-",
            )
        else:
            table.add_row(
                str(i),
                "[red]失败[/red]",
                result.error_message or "-",
                "-",
                "-",
                "-",
            )

    console.print(table)

    # 导致差异的诊断
    if compare_result.drg_diff:
        highlighted = comparator.highlight_differences(compare_result.results)
        if highlighted:
            cc_table = Table(
                title="[bold]导致差异的诊断[/bold]",
                show_header=True,
                header_style="bold red",
                border_style="red",
                pad_edge=False,
                box=None,
            )
            cc_table.add_column("诊断编码", style="cyan", width=12)
            cc_table.add_column("诊断名称", style="white", width=20)
            cc_table.add_column("原判断", style="yellow", justify="center", width=10)
            cc_table.add_column("新判断", style="red", justify="center", width=10)

            for h in highlighted:
                judgment1 = h.get("judgment1", "-")
                judgment2 = h.get("judgment2", "-")
                cc_table.add_row(
                    h.get("code", "-"),
                    h.get("name", "-"),
                    judgment1,
                    judgment2,
                )

            console.print(cc_table)


if __name__ == "__main__":
    app()
