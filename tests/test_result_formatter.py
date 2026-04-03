"""分组结果格式化器单元测试"""

import sys
import json
from pathlib import Path

# 确保 src 模块可导入
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.engine import DRGEngine, GroupResult
from src.result_formatter import ResultFormatter, format_result, format_multiple_results
from src.cc_mcc_judge import DiagnosisJudgment


def test_result_formatter_success():
    """测试成功分组的格式化"""
    engine = DRGEngine()
    result = engine.group(
        main_diagnosis={"code": "I21.0", "name": "急性前壁心肌梗死"},
        secondary_diagnoses=[
            {"code": "I10", "name": "原发性高血压"}
        ]
    )

    formatter = ResultFormatter(result)
    assert result.success is True

    # 测试 to_dict
    d = formatter.to_dict()
    assert d["success"] is True
    assert d["grouping"]["mdc"]["code"] == "MDC05"
    assert d["grouping"]["adrg"]["code"] == "FJ31"
    assert d["billing"]["weight"] is not None
    assert d["billing"]["rate"] == 10000.0
    assert d["tier"] == "B"

    print("✓ test_result_formatter_success")


def test_result_formatter_failure():
    """测试失败分组的格式化"""
    result = GroupResult(
        success=False,
        error_message="无法匹配主诊断: INVALID"
    )

    formatter = ResultFormatter(result)
    d = formatter.to_dict()

    assert d["success"] is False
    assert d["error"] == "无法匹配主诊断: INVALID"

    print("✓ test_result_formatter_failure")


def test_to_json():
    """测试 JSON 格式化"""
    engine = DRGEngine()
    result = engine.group(
        main_diagnosis={"code": "I21.0", "name": "急性前壁心肌梗死"}
    )

    formatter = ResultFormatter(result)
    json_str = formatter.to_json()

    # 验证是有效 JSON
    parsed = json.loads(json_str)
    assert parsed["success"] is True
    assert "grouping" in parsed

    # 验证 indent 参数
    json_str_no_indent = formatter.to_json(indent=None)
    assert json_str_no_indent == json.dumps(json.loads(json_str), ensure_ascii=False)

    print("✓ test_to_json")


def test_to_json_with_cc_mcc():
    """测试带 CC/MCC 详情的 JSON 格式化"""
    engine = DRGEngine()
    result = engine.group(
        main_diagnosis={"code": "I21.0", "name": "急性前壁心肌梗死"},
        secondary_diagnoses=[
            {"code": "I21.9", "name": "急性心肌梗死"},  # MCC
            {"code": "I10", "name": "原发性高血压"},  # CC
        ]
    )

    formatter = ResultFormatter(result)
    json_str = formatter.to_json()
    parsed = json.loads(json_str)

    assert "cc_mcc_detail" in parsed
    assert len(parsed["cc_mcc_detail"]) == 2

    # 找到 MCC 和 CC
    judgments = {j["judgment"] for j in parsed["cc_mcc_detail"]}
    assert "MCC" in judgments
    assert "CC" in judgments

    print("✓ test_to_json_with_cc_mcc")


def test_to_markdown():
    """测试 Markdown 格式化"""
    engine = DRGEngine()
    result = engine.group(
        main_diagnosis={"code": "I21.0", "name": "急性前壁心肌梗死"},
        secondary_diagnoses=[
            {"code": "I10", "name": "原发性高血压"}
        ]
    )

    formatter = ResultFormatter(result)
    md = formatter.to_markdown()

    # 验证包含关键内容
    assert "## DRG 分组结果" in md
    assert "MDC05" in md
    assert "FJ31" in md
    assert "### 基本信息" in md
    assert "### 费用信息" in md
    assert "### 次诊断 CC/MCC 判定" in md
    assert "DRG 权重" in md
    assert "预估收入" in md

    print("✓ test_to_markdown")


def test_to_markdown_failure():
    """测试失败分组的 Markdown 格式化"""
    result = GroupResult(
        success=False,
        error_message="测试错误"
    )

    formatter = ResultFormatter(result)
    md = formatter.to_markdown()

    assert "## 分组失败" in md
    assert "测试错误" in md

    print("✓ test_to_markdown_failure")


def test_format_result_function():
    """测试便捷格式化函数"""
    engine = DRGEngine()
    result = engine.group(
        main_diagnosis={"code": "I21.0", "name": "急性前壁心肌梗死"}
    )

    # JSON 格式
    json_output = format_result(result, format_type="json")
    assert "MDC05" in json_output

    # Markdown 格式
    md_output = format_result(result, format_type="markdown")
    assert "## DRG 分组结果" in md_output

    print("✓ test_format_result_function")


def test_format_multiple_results():
    """测试多结果格式化"""
    engine = DRGEngine()

    result1 = engine.group(
        main_diagnosis={"code": "I21.0", "name": "急性前壁心肌梗死"}
    )
    result2 = engine.group(
        main_diagnosis={"code": "I21.0", "name": "急性前壁心肌梗死"},
        secondary_diagnoses=[
            {"code": "I10", "name": "原发性高血压"}
        ]
    )

    results = [result1, result2]

    # JSON 格式
    json_output = format_multiple_results(results, format_type="json")
    parsed = json.loads(json_output)
    assert len(parsed) == 2

    # Markdown 格式
    md_output = format_multiple_results(results, format_type="markdown")
    assert "# DRG 分组对比报告" in md_output
    assert "## 组合 1" in md_output
    assert "## 组合 2" in md_output

    print("✓ test_format_multiple_results")


def test_tier_info_in_formatter():
    """测试分层信息在格式化结果中正确显示"""
    engine = DRGEngine()

    # A 层 (MCC)
    result_a = engine.group(
        main_diagnosis={"code": "I21.0", "name": "急性前壁心肌梗死"},
        secondary_diagnoses=[
            {"code": "I21.9", "name": "急性心肌梗死"}
        ]
    )
    formatter_a = ResultFormatter(result_a)
    md_a = formatter_a.to_markdown()
    assert "A" in md_a
    assert "严重并发症" in md_a

    # B 层 (CC)
    result_b = engine.group(
        main_diagnosis={"code": "I21.0", "name": "急性前壁心肌梗死"},
        secondary_diagnoses=[
            {"code": "I10", "name": "原发性高血压"}
        ]
    )
    formatter_b = ResultFormatter(result_b)
    md_b = formatter_b.to_markdown()
    assert "B" in md_b
    assert "并发症" in md_b

    # C 层 (无)
    result_c = engine.group(
        main_diagnosis={"code": "I21.0", "name": "急性前壁心肌梗死"},
        secondary_diagnoses=[
            {"code": "Z87.1", "name": "个人史-消化系统疾病"}
        ]
    )
    formatter_c = ResultFormatter(result_c)
    md_c = formatter_c.to_markdown()
    assert "C" in md_c
    assert "无并发症" in md_c

    print("✓ test_tier_info_in_formatter")


def test_procedure_matched_result():
    """测试手术操作匹配结果的格式化"""
    engine = DRGEngine()

    result = engine.group(
        main_diagnosis={"code": "I20.9", "name": "冠心病"},
        procedures=[
            {"code": "36.06", "name": "经皮冠状动脉药物洗脱支架植入术"}
        ]
    )

    formatter = ResultFormatter(result)
    d = formatter.to_dict()

    assert d["success"] is True
    assert d["grouping"]["adrg"]["code"] == "FJ61"
    assert d["matched_by"] == "procedure"

    md = formatter.to_markdown()
    assert "手术操作匹配" in md

    print("✓ test_procedure_matched_result")


def test_cc_mcc_detail_in_output():
    """测试 CC/MCC 详情在输出中正确显示"""
    engine = DRGEngine()

    result = engine.group(
        main_diagnosis={"code": "I21.0", "name": "急性前壁心肌梗死"},
        secondary_diagnoses=[
            {"code": "I21.9", "name": "急性心肌梗死"},  # MCC
            {"code": "I48.9", "name": "心房颤动"},  # CC
            {"code": "E11.9", "name": "2型糖尿病无并发症"},  # CC
        ]
    )

    formatter = ResultFormatter(result)

    # JSON 输出
    json_str = formatter.to_json()
    parsed = json.loads(json_str)

    cc_mcc_details = parsed["cc_mcc_detail"]
    assert len(cc_mcc_details) == 3

    # Markdown 输出
    md = formatter.to_markdown()
    assert "次诊断 CC/MCC 判定" in md
    assert "I21.9" in md
    assert "I48.9" in md
    assert "E11.9" in md
    assert "MCC" in md
    assert "CC" in md

    print("✓ test_cc_mcc_detail_in_output")


# ==================== 边界条件测试 ====================

def test_formatter_with_zero_weight():
    """测试零权重结果的格式化"""
    # 创建一个零权重的假结果
    result = GroupResult(
        success=True,
        mdc_code="MDC05",
        mdc_name="循环系统疾病",
        adrg_code="FJ31",
        adrg_name="急性心肌梗死",
        drg_code="FJ31C",
        drg_name="急性心肌梗死",
        weight=0.0,
        rate=10000,
        estimated_income=0.0,
        tier="C",
        matched_by="diagnosis",
    )

    formatter = ResultFormatter(result)
    d = formatter.to_dict()

    assert d["billing"]["weight"] == 0.0
    assert d["billing"]["estimated_income"] == 0.0

    json_str = formatter.to_json()
    parsed = json.loads(json_str)
    assert parsed["billing"]["weight"] == 0.0

    print("✓ test_formatter_with_zero_weight")


def test_formatter_with_empty_cc_mcc_detail():
    """测试空 CC/MCC 详情列表的格式化"""
    engine = DRGEngine()
    result = engine.group(
        main_diagnosis={"code": "K35.9", "name": "急性阑尾炎"},
        secondary_diagnoses=[]  # 无次诊断
    )

    formatter = ResultFormatter(result)
    d = formatter.to_dict()

    assert d["cc_mcc_detail"] == []

    md = formatter.to_markdown()
    # 应该显示"无"或"不涉及"
    print("✓ test_formatter_with_empty_cc_mcc_detail")


def test_formatter_with_missing_matched_by():
    """测试缺少 matched_by 字段的结果"""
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
        matched_by=None,  # 明确设为 None
    )

    formatter = ResultFormatter(result)
    d = formatter.to_dict()

    assert d["matched_by"] is None
    print("✓ test_formatter_with_missing_matched_by")


def test_formatter_with_very_long_diagnosis_name():
    """测试超长诊断名称的格式化"""
    engine = DRGEngine()
    result = engine.group(
        main_diagnosis={"code": "I21.0", "name": "A" * 500},  # 超长名称
        secondary_diagnoses=[
            {"code": "I10", "name": "B" * 500}
        ]
    )

    formatter = ResultFormatter(result)
    md = formatter.to_markdown()

    # 应该能正常处理超长字符串（不抛出异常）
    assert len(md) > 0
    assert "DRG" in md
    print("✓ test_formatter_with_very_long_diagnosis_name")


def test_formatter_with_none_tier():
    """测试 tier 为 None 的结果"""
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
        tier=None,  # 明确设为 None
        matched_by="diagnosis",
    )

    formatter = ResultFormatter(result)
    d = formatter.to_dict()

    assert d["tier"] is None
    print("✓ test_formatter_with_none_tier")


def test_formatter_multiple_results_with_failures():
    """测试包含失败结果的多结果格式化"""
    engine = DRGEngine()

    result1 = engine.group(
        main_diagnosis={"code": "I21.0", "name": "急性前壁心肌梗死"}
    )
    result2 = GroupResult(
        success=False,
        error_message="测试失败"
    )

    results = [result1, result2]
    md = format_multiple_results(results, format_type="markdown")

    assert "# DRG 分组对比报告" in md
    assert "## 组合 1" in md
    assert "## 组合 2" in md
    assert "分组失败" in md
    print("✓ test_formatter_multiple_results_with_failures")


def test_formatter_json_with_special_characters():
    """测试含特殊字符的 JSON 格式化"""
    engine = DRGEngine()
    result = engine.group(
        main_diagnosis={"code": "I21.0", "name": "急性'心肌\"梗死\n换行"},
    )

    formatter = ResultFormatter(result)
    json_str = formatter.to_json()

    # 应该能正确处理特殊字符
    parsed = json.loads(json_str)
    assert parsed["success"] is True
    print("✓ test_formatter_json_with_special_characters")


def test_formatter_to_console_table_no_exception():
    """测试 to_console_table 不抛出异常"""
    engine = DRGEngine()
    result = engine.group(
        main_diagnosis={"code": "I21.0", "name": "急性前壁心肌梗死"},
        secondary_diagnoses=[
            {"code": "I10", "name": "高血压"}
        ]
    )

    formatter = ResultFormatter(result)

    # 应该不抛出异常（可能有输出也可能没有，取决于终端）
    try:
        formatter.to_console_table()
    except Exception as e:
        pytest.fail(f"to_console_table raised exception: {e}")

    print("✓ test_formatter_to_console_table_no_exception")


if __name__ == "__main__":
    test_result_formatter_success()
    test_result_formatter_failure()
    test_to_json()
    test_to_json_with_cc_mcc()
    test_to_markdown()
    test_to_markdown_failure()
    test_format_result_function()
    test_format_multiple_results()
    test_tier_info_in_formatter()
    test_procedure_matched_result()
    test_cc_mcc_detail_in_output()
    print("\n✅ 所有测试通过!")
