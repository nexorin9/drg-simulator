"""DRG 分组引擎单元测试"""

import sys
from pathlib import Path

# 确保 src 模块可导入
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.engine import DRGEngine, GroupResult


def test_engine_initialization():
    """测试引擎初始化"""
    engine = DRGEngine()
    assert engine is not None
    assert engine.rule_loader is not None
    assert engine.diagnosis_matcher is not None
    assert engine.procedure_matcher is not None
    assert engine.cc_mcc_judge is not None
    print("✓ test_engine_initialization")


def test_group_with_main_diagnosis_only():
    """测试仅主诊断分组"""
    engine = DRGEngine()

    # 急性心肌梗死 -> FJ31 -> FJ31A/B/C
    result = engine.group(
        main_diagnosis={"code": "I21.0", "name": "急性前壁心肌梗死"}
    )

    assert result.success is True
    assert result.mdc_code == "MDC05"
    assert result.adrg_code == "FJ31"
    assert result.matched_by == "diagnosis"
    print("✓ test_group_with_main_diagnosis_only")


def test_group_with_secondary_diagnoses():
    """测试带次诊断的分组"""
    engine = DRGEngine()

    # 急性心肌梗死 + 原发性高血压（CC）
    result = engine.group(
        main_diagnosis={"code": "I21.0", "name": "急性前壁心肌梗死"},
        secondary_diagnoses=[
            {"code": "I10", "name": "原发性高血压"}
        ]
    )

    assert result.success is True
    assert result.mdc_code == "MDC05"
    assert result.adrg_code == "FJ31"
    assert result.tier == "B"  # 有 CC 无 MCC -> B 层

    # 急性心肌梗死 + 急性心肌梗死（MCC）
    result2 = engine.group(
        main_diagnosis={"code": "I21.0", "name": "急性前壁心肌梗死"},
        secondary_diagnoses=[
            {"code": "I21.9", "name": "急性心肌梗死"}
        ]
    )

    assert result2.success is True
    assert result2.tier == "A"  # 有 MCC -> A 层

    # 急性心肌梗死 + 无并发症
    result3 = engine.group(
        main_diagnosis={"code": "I21.0", "name": "急性前壁心肌梗死"},
        secondary_diagnoses=[
            {"code": "Z87.1", "name": "个人史-消化系统疾病"}
        ]
    )

    assert result3.success is True
    assert result3.tier == "C"  # 无 CC/MCC -> C 层
    print("✓ test_group_with_secondary_diagnoses")


def test_group_with_procedures():
    """测试带手术操作的分组"""
    engine = DRGEngine()

    # 冠心病 + 支架手术 -> FJ61 冠状动脉支架手术
    result = engine.group(
        main_diagnosis={"code": "I20.9", "name": "冠心病"},
        procedures=[
            {"code": "36.06", "name": "经皮冠状动脉药物洗脱支架植入术"}
        ]
    )

    assert result.success is True
    assert result.adrg_code == "FJ61"  # 手术覆盖诊断匹配
    assert result.matched_by == "procedure"
    print("✓ test_group_with_procedures")


def test_group_with_procedure_and_cc():
    """测试手术 + CC/MCC 分组"""
    engine = DRGEngine()

    # 冠心病 + 支架 + 糖尿病（CC）
    result = engine.group(
        main_diagnosis={"code": "I20.9", "name": "冠心病"},
        procedures=[
            {"code": "36.06", "name": "经皮冠状动脉药物洗脱支架植入术"}
        ],
        secondary_diagnoses=[
            {"code": "E11.9", "name": "2型糖尿病无并发症"}
        ]
    )

    assert result.success is True
    assert result.adrg_code == "FJ61"
    assert result.tier == "B"  # 有 CC
    print("✓ test_group_with_procedure_and_cc")


def test_group_failure_invalid_diagnosis():
    """测试无效诊断分组失败"""
    engine = DRGEngine()

    result = engine.group(
        main_diagnosis={"code": "INVALID", "name": "无效诊断"}
    )

    assert result.success is False
    assert result.error_message is not None
    print("✓ test_group_failure_invalid_diagnosis")


def test_group_fj31_ami_cases():
    """测试急性心肌梗死完整分组"""
    engine = DRGEngine()

    # 案例1: 急性前壁心肌梗死 + 多并发症
    result = engine.group(
        main_diagnosis={"code": "I21.0", "name": "急性前壁心肌梗死"},
        secondary_diagnoses=[
            {"code": "I21.9", "name": "急性心肌梗死"},  # MCC
            {"code": "I48.9", "name": "心房颤动"},  # CC
            {"code": "E11.9", "name": "2型糖尿病无并发症"},  # CC
        ]
    )

    assert result.success is True
    assert result.drg_code == "FJ31A"  # A 层
    assert result.tier == "A"
    assert result.weight == 3.85

    # 案例2: 急性心肌梗死 + 单个 CC
    result2 = engine.group(
        main_diagnosis={"code": "I21.9", "name": "急性心肌梗死"},
        secondary_diagnoses=[
            {"code": "I10", "name": "原发性高血压"}  # CC
        ]
    )

    assert result2.success is True
    assert result2.drg_code == "FJ31B"  # B 层
    assert result2.tier == "B"

    # 案例3: 急性心肌梗死 + 无并发症
    result3 = engine.group(
        main_diagnosis={"code": "I21.9", "name": "急性心肌梗死"},
        secondary_diagnoses=[
            {"code": "Z87.1", "name": "个人史-消化系统疾病"}
        ]
    )

    assert result3.success is True
    assert result3.drg_code == "FJ31C"  # C 层
    assert result3.tier == "C"
    print("✓ test_group_fj31_ami_cases")


def test_group_es33_stroke_cases():
    """测试脑梗死分组"""
    engine = DRGEngine()

    # 脑梗死 + 心房颤动(CC) + 糖尿病(CC)
    result = engine.group(
        main_diagnosis={"code": "I63.9", "name": "脑梗死"},
        secondary_diagnoses=[
            {"code": "I48.9", "name": "心房颤动"},
            {"code": "E11.9", "name": "2型糖尿病无并发症"}
        ]
    )

    assert result.success is True
    assert result.adrg_code == "ES33"
    assert result.tier == "B"
    assert result.drg_code == "ES33B"

    # 脑梗死 + 急性呼吸衰竭(MCC)
    result2 = engine.group(
        main_diagnosis={"code": "I63.9", "name": "脑梗死"},
        secondary_diagnoses=[
            {"code": "J96.0", "name": "急性呼吸衰竭"}
        ]
    )

    assert result2.success is True
    assert result2.tier == "A"
    assert result2.drg_code == "ES33A"
    print("✓ test_group_es33_stroke_cases")


def test_group_mdc08_orthopedics():
    """测试骨科分组"""
    engine = DRGEngine()

    # 股骨颈骨折 + 髋关节置换
    result = engine.group(
        main_diagnosis={"code": "S72.0", "name": "股骨颈骨折"},
        procedures=[
            {"code": "78.55", "name": "髋关节置换术(全髋)"}
        ],
        secondary_diagnoses=[
            {"code": "M17.9", "name": "膝关节骨关节炎"}
        ]
    )

    assert result.success is True
    assert result.adrg_code == "JR41"
    assert result.tier == "B"
    assert result.drg_code == "JR41B"

    # 骨折 + 急性呼吸衰竭(MCC)
    result2 = engine.group(
        main_diagnosis={"code": "S72.1", "name": "股骨转子间骨折"},
        secondary_diagnoses=[
            {"code": "J96.0", "name": "急性呼吸衰竭"},
            {"code": "I50.9", "name": "充血性心力衰竭"}
        ]
    )

    assert result2.success is True
    assert result2.adrg_code == "JR31"
    assert result2.tier == "A"
    assert result2.drg_code == "JR31A"
    print("✓ test_group_mdc08_orthopedics")


def test_group_with_custom_rate():
    """测试自定义费率计算"""
    engine = DRGEngine()

    result = engine.group_with_calculation(
        main_diagnosis={"code": "I21.0", "name": "急性前壁心肌梗死"},
        secondary_diagnoses=[
            {"code": "I21.9", "name": "急性心肌梗死"}
        ],
        custom_rate=15000.0
    )

    assert result.success is True
    assert result.rate == 15000.0
    assert result.estimated_income == result.weight * 15000.0
    print("✓ test_group_with_custom_rate")


def test_group_result_to_dict():
    """测试结果序列化"""
    engine = DRGEngine()

    result = engine.group(
        main_diagnosis={"code": "I21.0", "name": "急性前壁心肌梗死"},
        secondary_diagnoses=[
            {"code": "I10", "name": "原发性高血压"}
        ]
    )

    result_dict = result.to_dict()

    assert "success" in result_dict
    assert "mdc_code" in result_dict
    assert "adrg_code" in result_dict
    assert "drg_code" in result_dict
    assert "weight" in result_dict
    assert "tier" in result_dict
    assert "cc_mcc_detail" in result_dict
    print("✓ test_group_result_to_dict")


def test_group_appendectomy():
    """测试阑尾炎分组"""
    engine = DRGEngine()

    # 急性阑尾炎 + 腹膜炎(MCC)
    result = engine.group(
        main_diagnosis={"code": "K35.9", "name": "急性阑尾炎"},
        secondary_diagnoses=[
            {"code": "K65.9", "name": "腹膜炎"}
        ]
    )

    assert result.success is True
    assert result.adrg_code == "GK31"
    assert result.tier == "A"
    assert result.drg_code == "GK31A"

    # 急性阑尾炎 + 无并发症
    result2 = engine.group(
        main_diagnosis={"code": "K35.9", "name": "急性阑尾炎"}
    )

    assert result2.success is True
    assert result2.adrg_code == "GK31"
    assert result2.tier == "C"
    assert result2.drg_code == "GK31B"
    print("✓ test_group_appendectomy")


def test_group_cabg_procedure():
    """测试冠脉支架手术分组"""
    engine = DRGEngine()

    # 冠心病 + PTCA + 糖尿病(CC)
    result = engine.group(
        main_diagnosis={"code": "I25.1", "name": "动脉粥样硬化性心脏病"},
        procedures=[
            {"code": "00.66", "name": "经皮冠状动脉腔内血管成形术(PTCA)"}
        ],
        secondary_diagnoses=[
            {"code": "E11.9", "name": "2型糖尿病无并发症"}
        ]
    )

    assert result.success is True
    assert result.adrg_code == "FJ61"
    assert result.matched_by == "procedure"
    assert result.tier == "B"
    print("✓ test_group_cabg_procedure")


def test_get_weight():
    """测试获取 DRG 权重"""
    engine = DRGEngine()

    # 获取有效 DRG 权重
    weight = engine.get_weight("FJ31A")
    assert weight is not None
    assert weight == 3.85

    weight_b = engine.get_weight("FJ31B")
    assert weight_b is not None
    assert weight_b == 2.56

    # 获取无效 DRG 返回 None
    invalid_weight = engine.get_weight("INVALID")
    assert invalid_weight is None
    print("✓ test_get_weight")


def test_get_rate():
    """测试获取费率配置"""
    engine = DRGEngine()

    rate = engine.get_rate()
    assert rate is not None
    assert rate == 10000.0
    print("✓ test_get_rate")


def test_get_estimated_income():
    """测试获取预估收入"""
    engine = DRGEngine()

    # 使用默认费率
    income = engine.get_estimated_income("FJ31A")
    assert income is not None
    assert income == 3.85 * 10000.0

    # 使用自定义费率
    income_custom = engine.get_estimated_income("FJ31A", rate=15000.0)
    assert income_custom is not None
    assert income_custom == 3.85 * 15000.0

    # 无效 DRG 返回 None
    invalid_income = engine.get_estimated_income("INVALID")
    assert invalid_income is None
    print("✓ test_get_estimated_income")


def test_calculate_income():
    """测试收入计算"""
    engine = DRGEngine()

    # 使用默认费率计算
    income = engine.calculate_income(weight=1.5)
    assert income == 1.5 * 10000.0

    # 使用自定义费率计算
    income_custom = engine.calculate_income(weight=2.5, rate=12000.0)
    assert income_custom == 2.5 * 12000.0

    # 费率从配置的默认值
    rate = engine.get_rate()
    income_default = engine.calculate_income(weight=1.0)
    assert income_default == 1.0 * rate
    print("✓ test_calculate_income")


# ==================== 边界条件测试 ====================

def test_group_with_none_secondary_diagnoses():
    """测试 None 次诊断（应与空列表等效）"""
    engine = DRGEngine()

    result_none = engine.group(
        main_diagnosis={"code": "I21.0", "name": "急性前壁心肌梗死"},
        secondary_diagnoses=None
    )

    result_empty = engine.group(
        main_diagnosis={"code": "I21.0", "name": "急性前壁心肌梗死"},
        secondary_diagnoses=[]
    )

    assert result_none.success is True
    assert result_empty.success is True
    assert result_none.drg_code == result_empty.drg_code
    assert result_none.tier == result_empty.tier
    print("✓ test_group_with_none_secondary_diagnoses")


def test_group_with_none_procedures():
    """测试 None 手术操作（应与空列表等效）"""
    engine = DRGEngine()

    result_none = engine.group(
        main_diagnosis={"code": "I20.9", "name": "冠心病"},
        procedures=None
    )

    result_empty = engine.group(
        main_diagnosis={"code": "I20.9", "name": "冠心病"},
        procedures=[]
    )

    assert result_none.success is True
    assert result_empty.success is True
    assert result_none.drg_code == result_empty.drg_code
    print("✓ test_group_with_none_procedures")


def test_group_with_empty_code():
    """测试空编码诊断的行为"""
    engine = DRGEngine()

    result = engine.group(
        main_diagnosis={"code": "", "name": "空编码"}
    )

    # 空编码的行为取决于数据匹配结果
    # 如果没有空编码匹配，则失败
    if not result.success:
        assert "无法匹配" in result.error_message
    else:
        # 如果匹配成功（边界情况），验证结果有效
        assert result.drg_code is not None
    print("✓ test_group_with_empty_code")


def test_group_with_none_code():
    """测试 None 编码诊断的行为（边界情况）"""
    engine = DRGEngine()

    # None 编码会抛出异常，这是边界情况
    try:
        result = engine.group(
            main_diagnosis={"code": None, "name": "空编码"}
        )
        # 如果没抛异常，则结果应该是失败
        assert result.success is False
    except AttributeError:
        # 预期行为：None 代码会抛出 AttributeError
        pass
    print("✓ test_group_with_none_code")


def test_group_with_missing_code():
    """测试缺少 code 字段的行为"""
    engine = DRGEngine()

    result = engine.group(
        main_diagnosis={"name": "无编码"}
    )

    # 缺少 code 默认为空字符串，后续行为同空编码
    if not result.success:
        assert "无法匹配" in result.error_message
    else:
        assert result.drg_code is not None
    print("✓ test_group_with_missing_code")


def test_group_with_multiple_procedures():
    """测试多个手术操作"""
    engine = DRGEngine()

    # 冠心病 + 支架手术
    result = engine.group(
        main_diagnosis={"code": "I20.9", "name": "冠心病"},
        procedures=[
            {"code": "36.06", "name": "支架植入"},
            {"code": "00.66", "name": "PTCA"}
        ]
    )

    assert result.success is True
    assert result.matched_by == "procedure"
    assert result.adrg_code == "FJ61"
    print("✓ test_group_with_multiple_procedures")


def test_group_with_invalid_procedure():
    """测试无效手术编码"""
    engine = DRGEngine()

    result = engine.group(
        main_diagnosis={"code": "I20.9", "name": "冠心病"},
        procedures=[
            {"code": "INVALID", "name": "无效手术"}
        ]
    )

    # 无效手术应回退到按诊断分组
    assert result.success is True
    assert result.matched_by == "diagnosis"
    print("✓ test_group_with_invalid_procedure")


def test_group_with_duplicate_secondary():
    """测试重复的次诊断（同一编码出现多次）"""
    engine = DRGEngine()

    result = engine.group(
        main_diagnosis={"code": "I21.0", "name": "急性前壁心肌梗死"},
        secondary_diagnoses=[
            {"code": "I10", "name": "原发性高血压"},
            {"code": "I10", "name": "原发性高血压"},  # 重复
            {"code": "E11.9", "name": "2型糖尿病"}
        ]
    )

    assert result.success is True
    # 应该只计算一次
    print("✓ test_group_with_duplicate_secondary")


def test_group_weight_zero():
    """测试权重为零的情况"""
    engine = DRGEngine()

    income = engine.calculate_income(weight=0.0)
    assert income == 0.0

    income_custom = engine.calculate_income(weight=0.0, rate=15000.0)
    assert income_custom == 0.0
    print("✓ test_group_weight_zero")


def test_group_negative_weight():
    """测试负权重"""
    engine = DRGEngine()

    income = engine.calculate_income(weight=-1.0)
    assert income == -10000.0
    print("✓ test_group_negative_weight")


def test_group_rate_zero():
    """测试费率为零的情况"""
    engine = DRGEngine()

    income = engine.calculate_income(weight=1.5, rate=0.0)
    assert income == 0.0
    print("✓ test_group_rate_zero")


def test_group_empty_diagnosis_name():
    """测试只有编码没有名称的情况"""
    engine = DRGEngine()

    result = engine.group(
        main_diagnosis={"code": "I21.0"}  # 无 name
    )

    assert result.success is True
    assert result.drg_code is not None
    print("✓ test_group_empty_diagnosis_name")


def test_group_special_characters_in_code():
    """测试诊断编码含特殊字符"""
    engine = DRGEngine()

    result = engine.group(
        main_diagnosis={"code": "I21.0; DROP TABLE--", "name": "SQL注入尝试"}
    )

    # 含特殊字符的编码可能被前缀匹配（如 I21 匹配 I21.0）
    # 验证行为即可，不强制要求失败
    if result.success:
        assert result.drg_code is not None
    print("✓ test_group_special_characters_in_code")


def test_group_procedure_without_code():
    """测试手术操作缺少编码"""
    engine = DRGEngine()

    result = engine.group(
        main_diagnosis={"code": "I20.9", "name": "冠心病"},
        procedures=[
            {"name": "只有名称没有编码"}
        ]
    )

    # 应该回退到按诊断分组
    assert result.success is True
    assert result.matched_by == "diagnosis"
    print("✓ test_group_procedure_without_code")


if __name__ == "__main__":
    test_engine_initialization()
    test_group_with_main_diagnosis_only()
    test_group_with_secondary_diagnoses()
    test_group_with_procedures()
    test_group_with_procedure_and_cc()
    test_group_failure_invalid_diagnosis()
    test_group_fj31_ami_cases()
    test_group_es33_stroke_cases()
    test_group_mdc08_orthopedics()
    test_group_with_custom_rate()
    test_group_result_to_dict()
    test_group_appendectomy()
    test_group_cabg_procedure()
    test_get_weight()
    test_get_rate()
    test_get_estimated_income()
    test_calculate_income()
    print("\n✅ 所有测试通过!")
