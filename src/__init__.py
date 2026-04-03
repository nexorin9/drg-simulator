"""DRG诊断选择实时分组模拟器

帮助临床医生在填写诊断时，实时模拟不同主次诊断组合的DRG分组结果和医保收入差异。
"""

from .rules_loader import RuleLoader
from .diagnosis_matcher import DiagnosisMatcher
from .procedure_matcher import ProcedureMatcher
from .cc_mcc_judge import CC_MCC_Judge
from .engine import DRGEngine, GroupResult
from .result_formatter import ResultFormatter
from .comparator import Comparator

__version__ = "0.1.0"

__all__ = [
    "RuleLoader",
    "DiagnosisMatcher",
    "ProcedureMatcher",
    "CC_MCC_Judge",
    "DRGEngine",
    "GroupResult",
    "ResultFormatter",
    "Comparator",
]
