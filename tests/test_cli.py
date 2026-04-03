"""CLI 集成测试"""

import json
from typer.testing import CliRunner

from src.cli import app

runner = CliRunner()


class TestListMdcs:
    """测试 list-mdcs 命令"""

    def test_list_mdcs_basic(self):
        """测试列出所有 MDC"""
        result = runner.invoke(app, ["list-mdcs"])
        assert result.exit_code == 0
        assert "MDC01" in result.stdout
        assert "MDC05" in result.stdout
        assert "神经系统" in result.stdout

    def test_list_mdcs_json(self):
        """测试 JSON 输出格式"""
        result = runner.invoke(app, ["list-mdcs", "--json"])
        assert result.exit_code == 0
        data = json.loads(result.stdout)
        assert isinstance(data, list)
        assert len(data) >= 5
        assert data[0]["code"] == "MDC01"


class TestListAdrgs:
    """测试 list-adrgs 命令"""

    def test_list_adrgs_basic(self):
        """测试列出指定 MDC 下的 ADRG"""
        result = runner.invoke(app, ["list-adrgs", "--mdc=MDC01"])
        assert result.exit_code == 0
        assert "ES31" in result.stdout
        assert "脑出血" in result.stdout

    def test_list_adrgs_json(self):
        """测试 JSON 输出格式"""
        result = runner.invoke(app, ["list-adrgs", "--mdc=MDC01", "--json"])
        assert result.exit_code == 0
        data = json.loads(result.stdout)
        assert isinstance(data, list)
        assert len(data) == 6  # MDC01 has 6 ADRG after data expansion

    def test_list_adrgs_invalid_mdc(self):
        """测试无效 MDC 编码"""
        result = runner.invoke(app, ["list-adrgs", "--mdc=INVALID"])
        assert result.exit_code == 0


class TestListDrgs:
    """测试 list-drgs 命令"""

    def test_list_drgs_basic(self):
        """测试列出指定 ADRG 下的 DRG"""
        result = runner.invoke(app, ["list-drgs", "--adrg=ES31"])
        assert result.exit_code == 0
        assert "ES31A" in result.stdout
        assert "ES31B" in result.stdout
        assert "权重" in result.stdout

    def test_list_drgs_json(self):
        """测试 JSON 输出格式"""
        result = runner.invoke(app, ["list-drgs", "--adrg=ES31", "--json"])
        assert result.exit_code == 0
        data = json.loads(result.stdout)
        assert isinstance(data, list)
        assert len(data) == 2
        assert data[0]["code"] == "ES31A"

    def test_list_drgs_invalid_adrg(self):
        """测试无效 ADRG 编码"""
        result = runner.invoke(app, ["list-drgs", "--adrg=INVALID"])
        assert result.exit_code == 0


class TestSearch:
    """测试 search 命令"""

    def test_search_diagnosis_by_code(self):
        """测试按编码搜索诊断"""
        result = runner.invoke(app, ["search", "--query=I21", "--type=diagnosis"])
        assert result.exit_code == 0
        assert "I21" in result.stdout
        assert "心肌梗死" in result.stdout

    def test_search_diagnosis_by_name(self):
        """测试按名称搜索诊断"""
        result = runner.invoke(app, ["search", "--query=心肌", "--type=diagnosis"])
        assert result.exit_code == 0

    def test_search_diagnosis_json(self):
        """测试诊断搜索 JSON 输出"""
        result = runner.invoke(app, ["search", "--query=I21", "--type=diagnosis", "--json"])
        assert result.exit_code == 0
        data = json.loads(result.stdout)
        assert isinstance(data, list)
        assert len(data) > 0
        assert data[0]["code"] == "I21.0"

    def test_search_procedure_by_code(self):
        """测试按编码搜索手术"""
        result = runner.invoke(app, ["search", "--query=36.06", "--type=procedure"])
        assert result.exit_code == 0
        assert "36.06" in result.stdout
        assert "支架" in result.stdout

    def test_search_procedure_json(self):
        """测试手术搜索 JSON 输出"""
        result = runner.invoke(app, ["search", "--query=36", "--type=procedure", "--json"])
        assert result.exit_code == 0
        data = json.loads(result.stdout)
        assert isinstance(data, list)
        assert len(data) > 0

    def test_search_invalid_type(self):
        """测试无效搜索类型"""
        result = runner.invoke(app, ["search", "--query=test", "--type=invalid"])
        assert result.exit_code == 1


class TestSimulate:
    """测试 simulate 命令"""

    def test_simulate_basic(self):
        """测试基本分组模拟"""
        result = runner.invoke(app, ["simulate", "--main=I21.0"])
        assert result.exit_code == 0
        assert "MDC05" in result.stdout
        assert "FJ31" in result.stdout
        assert "分组结果" in result.stdout

    def test_simulate_with_secondary(self):
        """测试带次诊断的分组"""
        result = runner.invoke(app, ["simulate", "--main=I21.0", "--secondary=I10"])
        assert result.exit_code == 0
        assert "MDC05" in result.stdout

    def test_simulate_with_procedure(self):
        """测试带手术操作的分组"""
        result = runner.invoke(app, ["simulate", "--main=I21.0", "--procedure=36.06"])
        assert result.exit_code == 0
        assert "FJ61" in result.stdout
        assert "支架" in result.stdout

    def test_simulate_full(self):
        """测试完整参数分组"""
        result = runner.invoke(
            app,
            ["simulate", "--main=I21.0", "--secondary=I10,E11.9", "--procedure=36.06,36.07"],
        )
        assert result.exit_code == 0
        assert "MDC05" in result.stdout

    def test_simulate_json(self):
        """测试 JSON 输出"""
        result = runner.invoke(app, ["simulate", "--main=I21.0", "--json"])
        assert result.exit_code == 0
        data = json.loads(result.stdout)
        assert data["success"] is True
        assert data["grouping"]["mdc"]["code"] == "MDC05"
        assert data["grouping"]["adrg"]["code"] == "FJ31"


class TestCompare:
    """测试 compare 命令"""

    def test_compare_basic(self):
        """测试基本对比"""
        result = runner.invoke(app, ["compare", "-c", "I21.0;I10|I21.0;I10,E11.9"])
        assert result.exit_code == 0
        assert "DRG 组合对比" in result.stdout
        assert "FJ31" in result.stdout
        assert "差异摘要" in result.stdout

    def test_compare_with_procedure(self):
        """测试带手术的对比"""
        result = runner.invoke(app, ["compare", "-c", "I21.0;;36.06|I21.0;;36.07"])
        assert result.exit_code == 0
        assert "DRG 组合对比" in result.stdout
        assert "FJ61" in result.stdout

    def test_compare_json(self):
        """测试 JSON 输出"""
        result = runner.invoke(app, ["compare", "-c", "I21.0;I10|I21.0;I10,E11.9", "--json"])
        assert result.exit_code == 0
        data = json.loads(result.stdout)
        assert "results" in data
        assert len(data["results"]) == 2
        assert "differences" in data
        assert data["results"][0]["success"] is True
        assert data["results"][1]["success"] is True

    def test_compare_income_diff(self):
        """测试收入差异显示"""
        # 不同的主诊断应该有收入差异
        result = runner.invoke(app, ["compare", "-c", "I21.0|I21.0;I10"])
        assert result.exit_code == 0
        # 检查是否有对比结果输出
        assert "组合" in result.stdout

    def test_compare_single_combo(self):
        """测试单个组合（应该警告）"""
        result = runner.invoke(app, ["compare", "-c", "I21.0"])
        assert result.exit_code == 0
        assert "至少需要 2 个组合" in result.stdout

    def test_compare_invalid_format(self):
        """测试无效格式"""
        result = runner.invoke(app, ["compare", "-c", "I21.0;I10;36.06;I10"])
        assert result.exit_code == 0
        # 应该能处理但可能产生意外结果或错误


class TestVersion:
    """测试版本信息"""

    def test_version_flag(self):
        """测试 --version 参数"""
        result = runner.invoke(app, ["--version"])
        assert result.exit_code == 0
        assert "0.1.0" in result.stdout
