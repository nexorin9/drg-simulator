"""多诊断组合对比分析器测试"""

import pytest

from src.comparator import Comparator, CompareResult, DifferenceItem
from src.engine import DRGEngine, GroupResult


class TestComparatorInit:
    """Comparator 初始化测试"""

    def test_init_with_engine(self):
        """使用自定义引擎初始化"""
        engine = DRGEngine()
        comparator = Comparator(engine)
        assert comparator.engine is engine

    def test_init_without_engine(self):
        """不使用引擎初始化（创建新引擎）"""
        comparator = Comparator()
        assert comparator.engine is not None
        assert isinstance(comparator.engine, DRGEngine)


class TestCompareResult:
    """CompareResult 数据类测试"""

    def test_compare_result_init(self):
        """CompareResult 初始化"""
        result = CompareResult(
            results=[],
            differences=[],
            income_diff=1000.0,
            drg_diff=True,
        )
        assert result.results == []
        assert result.differences == []
        assert result.income_diff == 1000.0
        assert result.drg_diff is True

    def test_compare_result_to_dict(self):
        """CompareResult 转换为字典"""
        result = CompareResult(
            results=[],
            differences=[{"field": "drg_code", "values": ["AA11A", "AA11B"]}],
            income_diff=5000.0,
            drg_diff=True,
        )
        d = result.to_dict()
        assert d["income_diff"] == 5000.0
        assert d["drg_diff"] is True
        assert len(d["differences"]) == 1


class TestDifferenceItem:
    """DifferenceItem 数据类测试"""

    def test_difference_item_init(self):
        """DifferenceItem 初始化"""
        item = DifferenceItem(
            field="drg_code",
            values=["AA11A", "AA11B"],
            impact="DRG 分组变化",
            description="DRG 编码发生变化",
        )
        assert item.field == "drg_code"
        assert len(item.values) == 2
        assert item.impact == "DRG 分组变化"

    def test_difference_item_to_dict(self):
        """DifferenceItem 转换为字典"""
        item = DifferenceItem(
            field="weight",
            values=[1.5, 2.0],
            impact="权重增加",
            description="权重从 1.5 变为 2.0",
        )
        d = item.to_dict()
        assert d["field"] == "weight"
        assert d["values"] == [1.5, 2.0]


class TestComparatorCompare:
    """Comparator.compare() 测试"""

    def test_compare_single_combination(self):
        """测试单个组合（无对比）"""
        comparator = Comparator()

        combinations = [
            {
                "main_diagnosis": {"code": "I21.0", "name": "急性前壁心肌梗死"},
                "secondary_diagnoses": [],
                "procedures": [],
            }
        ]

        result = comparator.compare(combinations)
        assert len(result.results) == 1
        assert result.results[0].success is True
        assert len(result.differences) == 0

    def test_compare_two_combinations_no_diff(self):
        """测试两个相同组合（无差异）"""
        comparator = Comparator()

        combinations = [
            {
                "main_diagnosis": {"code": "I21.0", "name": "急性前壁心肌梗死"},
                "secondary_diagnoses": [],
                "procedures": [],
            },
            {
                "main_diagnosis": {"code": "I21.0", "name": "急性前壁心肌梗死"},
                "secondary_diagnoses": [],
                "procedures": [],
            },
        ]

        result = comparator.compare(combinations)
        assert len(result.results) == 2
        assert result.results[0].drg_code == result.results[1].drg_code
        assert len(result.differences) == 0

    def test_compare_with_secondary_diagnoses_diff(self):
        """测试次诊断不同的组合"""
        comparator = Comparator()

        # 组合1：无次诊断
        combo1 = {
            "main_diagnosis": {"code": "I63.9", "name": "脑梗死"},
            "secondary_diagnoses": [],
            "procedures": [],
        }

        # 组合2：伴有高血压（CC）
        combo2 = {
            "main_diagnosis": {"code": "I63.9", "name": "脑梗死"},
            "secondary_diagnoses": [{"code": "I10", "name": "原发性高血压"}],
            "procedures": [],
        }

        result = comparator.compare([combo1, combo2])

        assert len(result.results) == 2
        # 两次分组结果可能有差异（取决于 CC/MCC 判断）
        assert result.results[0].success is True
        assert result.results[1].success is True

    def test_compare_with_procedure_diff(self):
        """测试手术操作不同的组合"""
        comparator = Comparator()

        # 组合1：无手术
        combo1 = {
            "main_diagnosis": {"code": "I25.1", "name": "动脉粥样硬化性心脏病"},
            "secondary_diagnoses": [],
            "procedures": [],
        }

        # 组合2：有支架手术
        combo2 = {
            "main_diagnosis": {"code": "I25.1", "name": "动脉粥样硬化性心脏病"},
            "secondary_diagnoses": [],
            "procedures": [{"code": "36.06", "name": "支架植入"}],
        }

        result = comparator.compare([combo1, combo2])

        assert len(result.results) == 2
        assert result.results[0].success is True
        assert result.results[1].success is True
        # 手术可能改变 ADRG

    def test_compare_with_multiple_combinations(self):
        """测试多个组合对比"""
        comparator = Comparator()

        combinations = [
            {
                "main_diagnosis": {"code": "K35.9", "name": "急性阑尾炎"},
                "secondary_diagnoses": [],
                "procedures": [],
            },
            {
                "main_diagnosis": {"code": "K35.9", "name": "急性阑尾炎"},
                "secondary_diagnoses": [{"code": "K80.0", "name": "胆囊结石"}],
                "procedures": [],
            },
            {
                "main_diagnosis": {"code": "K35.9", "name": "急性阑尾炎"},
                "secondary_diagnoses": [{"code": "K80.0", "name": "胆囊结石"}, {"code": "I10", "name": "高血压"}],
                "procedures": [],
            },
        ]

        result = comparator.compare(combinations)
        assert len(result.results) == 3
        for r in result.results:
            assert r.success is True


class TestGenerateDiffReport:
    """generate_diff_report 测试"""

    def test_generate_diff_report_empty(self):
        """测试空结果"""
        comparator = Comparator()
        differences = comparator.generate_diff_report([])
        assert len(differences) == 0

    def test_generate_diff_report_single_result(self):
        """测试单个结果无差异"""
        comparator = Comparator()

        # 创建一个成功的分组结果
        result = GroupResult(
            success=True,
            mdc_code="MDC05",
            mdc_name="循环系统疾病",
            adrg_code="FJ31",
            adrg_name="急性心肌梗死",
            drg_code="FJ31A",
            drg_name="急性心肌梗死-严重",
            weight=1.5,
            rate=10000,
            estimated_income=15000,
            tier="A",
            matched_by="diagnosis",
        )

        differences = comparator.generate_diff_report([result])
        assert len(differences) == 0

    def test_generate_diff_report_weight_diff(self):
        """测试权重差异检测"""
        comparator = Comparator()

        result1 = GroupResult(
            success=True,
            mdc_code="MDC05",
            mdc_name="循环系统疾病",
            adrg_code="FJ31",
            adrg_name="急性心肌梗死",
            drg_code="FJ31C",
            drg_name="急性心肌梗死-无并发症",
            weight=1.0,
            rate=10000,
            estimated_income=10000,
            tier="C",
            matched_by="diagnosis",
        )

        result2 = GroupResult(
            success=True,
            mdc_code="MDC05",
            mdc_name="循环系统疾病",
            adrg_code="FJ31",
            adrg_name="急性心肌梗死",
            drg_code="FJ31A",
            drg_name="急性心肌梗死-严重",
            weight=2.0,
            rate=10000,
            estimated_income=20000,
            tier="A",
            matched_by="diagnosis",
        )

        differences = comparator.generate_diff_report([result1, result2])

        # 应该有 weight 差异
        weight_diff = next((d for d in differences if d["field"] == "weight"), None)
        assert weight_diff is not None
        assert weight_diff["values"] == [1.0, 2.0]

    def test_generate_diff_report_income_diff(self):
        """测试收入差异检测"""
        comparator = Comparator()

        result1 = GroupResult(
            success=True,
            mdc_code="MDC05",
            mdc_name="循环系统疾病",
            adrg_code="FJ31",
            adrg_name="急性心肌梗死",
            drg_code="FJ31C",
            drg_name="急性心肌梗死",
            weight=1.0,
            rate=10000,
            estimated_income=10000,
            tier="C",
            matched_by="diagnosis",
        )

        result2 = GroupResult(
            success=True,
            mdc_code="MDC05",
            mdc_name="循环系统疾病",
            adrg_code="FJ31",
            adrg_name="急性心肌梗死",
            drg_code="FJ31A",
            drg_name="急性心肌梗死",
            weight=2.0,
            rate=10000,
            estimated_income=20000,
            tier="A",
            matched_by="diagnosis",
        )

        differences = comparator.generate_diff_report([result1, result2])

        income_diff = next((d for d in differences if d["field"] == "estimated_income"), None)
        assert income_diff is not None


class TestHighlightDifferences:
    """highlight_differences 测试"""

    def test_highlight_empty_results(self):
        """测试空结果"""
        comparator = Comparator()
        highlighted = comparator.highlight_differences([])
        assert len(highlighted) == 0

    def test_highlight_single_result(self):
        """测试单个结果无差异"""
        comparator = Comparator()

        result = GroupResult(
            success=True,
            mdc_code="MDC05",
            mdc_name="循环系统疾病",
            adrg_code="FJ31",
            adrg_name="急性心肌梗死",
            drg_code="FJ31A",
            drg_name="急性心肌梗死",
            weight=1.5,
            tier="A",
            matched_by="diagnosis",
        )

        highlighted = comparator.highlight_differences([result])
        assert len(highlighted) == 0

    def test_highlight_with_cc_mcc_change(self):
        """测试 CC/MCC 判断变化"""
        comparator = Comparator()

        from src.cc_mcc_judge import DiagnosisJudgment

        result1 = GroupResult(
            success=True,
            mdc_code="MDC05",
            mdc_name="循环系统疾病",
            adrg_code="FJ31",
            adrg_name="急性心肌梗死",
            drg_code="FJ31C",
            drg_name="急性心肌梗死",
            weight=1.0,
            tier="C",
            matched_by="diagnosis",
            cc_mcc_detail=[
                DiagnosisJudgment("I10", "原发性高血压", "None"),
            ],
        )

        result2 = GroupResult(
            success=True,
            mdc_code="MDC05",
            mdc_name="循环系统疾病",
            adrg_code="FJ31",
            adrg_name="急性心肌梗死",
            drg_code="FJ31B",
            drg_name="急性心肌梗死",
            weight=1.3,
            tier="B",
            matched_by="diagnosis",
            cc_mcc_detail=[
                DiagnosisJudgment("I10", "原发性高血压", "CC"),
            ],
        )

        highlighted = comparator.highlight_differences([result1, result2])

        # 应该有差异（因为 I10 的判断从 None 变为 CC）
        assert len(highlighted) >= 1


class TestFormatComparison:
    """format_comparison 测试"""

    def test_format_json(self):
        """测试 JSON 格式"""
        comparator = Comparator()

        combo = {
            "main_diagnosis": {"code": "I21.0", "name": "急性前壁心肌梗死"},
            "secondary_diagnoses": [],
            "procedures": [],
        }

        result = comparator.compare([combo])
        json_str = comparator.format_comparison(result, "json")

        assert '"success": true' in json_str
        assert "MDC05" in json_str or "FJ31" in json_str

    def test_format_markdown(self):
        """测试 Markdown 格式"""
        comparator = Comparator()

        combo = {
            "main_diagnosis": {"code": "I21.0", "name": "急性前壁心肌梗死"},
            "secondary_diagnoses": [],
            "procedures": [],
        }

        result = comparator.compare([combo])
        md_str = comparator.format_comparison(result, "markdown")

        assert "DRG" in md_str
        assert "组合" in md_str


class TestIncomeCalculation:
    """收入计算测试"""

    def test_calculate_income_diff_no_diff(self):
        """测试无收入差异"""
        comparator = Comparator()

        result = GroupResult(
            success=True,
            mdc_code="MDC05",
            mdc_name="循环系统疾病",
            adrg_code="FJ31",
            adrg_name="急性心肌梗死",
            drg_code="FJ31A",
            drg_name="急性心肌梗死",
            weight=1.5,
            rate=10000,
            estimated_income=15000,
            tier="A",
            matched_by="diagnosis",
        )

        income_diff = comparator._calculate_income_diff([result])
        assert income_diff is None

    def test_calculate_income_diff_with_diff(self):
        """测试有收入差异"""
        comparator = Comparator()

        result1 = GroupResult(
            success=True,
            mdc_code="MDC05",
            mdc_name="循环系统疾病",
            adrg_code="FJ31",
            adrg_name="急性心肌梗死",
            drg_code="FJ31C",
            drg_name="急性心肌梗死",
            weight=1.0,
            rate=10000,
            estimated_income=10000,
            tier="C",
            matched_by="diagnosis",
        )

        result2 = GroupResult(
            success=True,
            mdc_code="MDC05",
            mdc_name="循环系统疾病",
            adrg_code="FJ31",
            adrg_name="急性心肌梗死",
            drg_code="FJ31A",
            drg_name="急性心肌梗死",
            weight=2.0,
            rate=10000,
            estimated_income=20000,
            tier="A",
            matched_by="diagnosis",
        )

        income_diff = comparator._calculate_income_diff([result1, result2])
        assert income_diff == 10000


class TestDRGDiff:
    """DRG 差异检测测试"""

    def test_check_drg_diff_no_diff(self):
        """测试无 DRG 差异"""
        comparator = Comparator()

        result = GroupResult(
            success=True,
            mdc_code="MDC05",
            mdc_name="循环系统疾病",
            adrg_code="FJ31",
            adrg_name="急性心肌梗死",
            drg_code="FJ31A",
            drg_name="急性心肌梗死",
            weight=1.5,
            tier="A",
            matched_by="diagnosis",
        )

        drg_diff = comparator._check_drg_diff([result])
        assert drg_diff is False

    def test_check_drg_diff_with_diff(self):
        """测试有 DRG 差异"""
        comparator = Comparator()

        result1 = GroupResult(
            success=True,
            mdc_code="MDC05",
            mdc_name="循环系统疾病",
            adrg_code="FJ31",
            adrg_name="急性心肌梗死",
            drg_code="FJ31C",
            drg_name="急性心肌梗死",
            weight=1.0,
            tier="C",
            matched_by="diagnosis",
        )

        result2 = GroupResult(
            success=True,
            mdc_code="MDC05",
            mdc_name="循环系统疾病",
            adrg_code="FJ31",
            adrg_name="急性心肌梗死",
            drg_code="FJ31A",
            drg_name="急性心肌梗死",
            weight=2.0,
            tier="A",
            matched_by="diagnosis",
        )

        drg_diff = comparator._check_drg_diff([result1, result2])
        assert drg_diff is True


class TestRealWorldScenarios:
    """真实场景测试"""

    def test_compare_myocardial_infarction_with_different_complications(self):
        """测试心肌梗死伴不同并发症组合"""
        comparator = Comparator()

        # 基础组合：单纯心肌梗死
        combo1 = {
            "main_diagnosis": {"code": "I21.0", "name": "急性前壁心肌梗死"},
            "secondary_diagnoses": [],
            "procedures": [],
        }

        # 组合2：心肌梗死 + 高血压
        combo2 = {
            "main_diagnosis": {"code": "I21.0", "name": "急性前壁心肌梗死"},
            "secondary_diagnoses": [{"code": "I10", "name": "原发性高血压"}],
            "procedures": [],
        }

        # 组合3：心肌梗死 + 高血压 + 糖尿病
        combo3 = {
            "main_diagnosis": {"code": "I21.0", "name": "急性前壁心肌梗死"},
            "secondary_diagnoses": [
                {"code": "I10", "name": "原发性高血压"},
                {"code": "E11.9", "name": "2型糖尿病"},
            ],
            "procedures": [],
        }

        result = comparator.compare([combo1, combo2, combo3])

        assert len(result.results) == 3
        for r in result.results:
            assert r.success is True
            assert r.mdc_code == "MDC05"

    def test_compare_appendicitis_with_and_without_complications(self):
        """测试阑尾炎伴/不伴并发症对比"""
        comparator = Comparator()

        # 单纯阑尾炎
        combo1 = {
            "main_diagnosis": {"code": "K35.9", "name": "急性阑尾炎"},
            "secondary_diagnoses": [],
            "procedures": [],
        }

        # 阑尾炎伴腹膜炎
        combo2 = {
            "main_diagnosis": {"code": "K35.9", "name": "急性阑尾炎"},
            "secondary_diagnoses": [{"code": "K65.9", "name": "腹膜炎"}],
            "procedures": [],
        }

        result = comparator.compare([combo1, combo2])

        assert len(result.results) == 2
        assert result.results[0].success is True
        assert result.results[1].success is True


# ==================== 边界条件测试 ====================

class TestComparatorBoundaryConditions:
    """Comparator 边界条件测试"""

    def test_compare_with_missing_main_diagnosis(self):
        """测试缺少主诊断的组合（空字典默认）"""
        comparator = Comparator()

        combinations = [
            {
                "secondary_diagnoses": [],
                "procedures": [],
            }
        ]

        # 空字典 main_diagnosis={} 会被处理，结果取决于数据匹配
        result = comparator.compare(combinations)
        assert len(result.results) == 1

    def test_compare_with_none_secondary_diagnoses(self):
        """测试次诊断为 None 的组合"""
        comparator = Comparator()

        combinations = [
            {
                "main_diagnosis": {"code": "I21.0", "name": "急性前壁心肌梗死"},
                "secondary_diagnoses": None,
                "procedures": [],
            }
        ]

        result = comparator.compare(combinations)
        assert len(result.results) == 1
        assert result.results[0].success is True

    def test_compare_with_none_procedures(self):
        """测试手术操作为 None 的组合"""
        comparator = Comparator()

        combinations = [
            {
                "main_diagnosis": {"code": "I21.0", "name": "急性前壁心肌梗死"},
                "secondary_diagnoses": [],
                "procedures": None,
            }
        ]

        result = comparator.compare(combinations)
        assert len(result.results) == 1
        assert result.results[0].success is True

    def test_compare_empty_combinations_list(self):
        """测试空组合列表"""
        comparator = Comparator()

        result = comparator.compare([])
        assert len(result.results) == 0

    def test_compare_all_failures(self):
        """测试所有组合都失败"""
        comparator = Comparator()

        combinations = [
            {
                "main_diagnosis": {"code": "INVALID1", "name": "无效诊断1"},
                "secondary_diagnoses": [],
                "procedures": [],
            },
            {
                "main_diagnosis": {"code": "INVALID2", "name": "无效诊断2"},
                "secondary_diagnoses": [],
                "procedures": [],
            },
        ]

        result = comparator.compare(combinations)

        assert len(result.results) == 2
        assert result.results[0].success is False
        assert result.results[1].success is False
        assert len(result.differences) == 0  # 都失败了，无差异可比

    def test_compare_identical_combinations(self):
        """测试完全相同的组合"""
        comparator = Comparator()

        combo = {
            "main_diagnosis": {"code": "I21.0", "name": "急性前壁心肌梗死"},
            "secondary_diagnoses": [{"code": "I10", "name": "高血压"}],
            "procedures": [],
        }

        result = comparator.compare([combo, combo])

        assert len(result.results) == 2
        assert result.results[0].drg_code == result.results[1].drg_code
        assert result.income_diff == 0.0  # 无差异时返回 0.0
        assert result.drg_diff is False

    def test_compare_multiple_procedures_difference(self):
        """测试多手术操作的差异对比"""
        comparator = Comparator()

        combo1 = {
            "main_diagnosis": {"code": "I25.1", "name": "动脉粥样硬化性心脏病"},
            "secondary_diagnoses": [],
            "procedures": [{"code": "36.06", "name": "支架1"}],
        }

        combo2 = {
            "main_diagnosis": {"code": "I25.1", "name": "动脉粥样硬化性心脏病"},
            "secondary_diagnoses": [],
            "procedures": [{"code": "00.66", "name": "PTCA"}],
        }

        result = comparator.compare([combo1, combo2])

        assert len(result.results) == 2
        assert result.results[0].success is True
        assert result.results[1].success is True

    def test_compare_mdc_change(self):
        """测试 MDC 变化的差异检测"""
        comparator = Comparator()

        # 神经系统疾病
        combo1 = {
            "main_diagnosis": {"code": "I63.9", "name": "脑梗死"},
            "secondary_diagnoses": [],
            "procedures": [],
        }

        # 循环系统疾病
        combo2 = {
            "main_diagnosis": {"code": "I21.0", "name": "急性心肌梗死"},
            "secondary_diagnoses": [],
            "procedures": [],
        }

        result = comparator.compare([combo1, combo2])

        assert len(result.results) == 2
        assert result.results[0].mdc_code != result.results[1].mdc_code

    def test_highlight_with_complete_equality(self):
        """测试完全相同的分组结果"""
        from src.cc_mcc_judge import DiagnosisJudgment

        comparator = Comparator()

        result = GroupResult(
            success=True,
            mdc_code="MDC05",
            mdc_name="循环系统疾病",
            adrg_code="FJ31",
            adrg_name="急性心肌梗死",
            drg_code="FJ31A",
            drg_name="急性心肌梗死",
            weight=1.5,
            tier="A",
            matched_by="diagnosis",
            cc_mcc_detail=[
                DiagnosisJudgment("I10", "原发性高血压", "CC"),
            ],
        )

        highlighted = comparator.highlight_differences([result, result])
        assert len(highlighted) == 0

    def test_diff_report_with_same_results(self):
        """测试相同结果的差异报告"""
        comparator = Comparator()

        result = GroupResult(
            success=True,
            mdc_code="MDC05",
            mdc_name="循环系统疾病",
            adrg_code="FJ31",
            adrg_name="急性心肌梗死",
            drg_code="FJ31A",
            drg_name="急性心肌梗死",
            weight=1.5,
            rate=10000,
            estimated_income=15000,
            tier="A",
            matched_by="diagnosis",
        )

        differences = comparator.generate_diff_report([result, result])
        assert len(differences) == 0

    def test_compare_with_empty_secondary_vs_none(self):
        """测试空列表次诊断 vs None 次诊断"""
        comparator = Comparator()

        combo1 = {
            "main_diagnosis": {"code": "I21.0", "name": "急性前壁心肌梗死"},
            "secondary_diagnoses": [],
            "procedures": [],
        }

        combo2 = {
            "main_diagnosis": {"code": "I21.0", "name": "急性前壁心肌梗死"},
            "secondary_diagnoses": None,
            "procedures": [],
        }

        result = comparator.compare([combo1, combo2])

        # 两者应该产生相同结果
        assert len(result.results) == 2
        assert result.results[0].drg_code == result.results[1].drg_code

    def test_format_comparison_with_unknown_format(self):
        """测试未知格式输出"""
        comparator = Comparator()

        combo = {
            "main_diagnosis": {"code": "I21.0", "name": "急性前壁心肌梗死"},
            "secondary_diagnoses": [],
            "procedures": [],
        }

        result = comparator.compare([combo])

        # 默认格式应该能处理
        output = comparator.format_comparison(result, format_type="unknown")
        assert output is not None
        assert len(output) > 0
