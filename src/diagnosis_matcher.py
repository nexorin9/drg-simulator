"""主诊断匹配模块

根据 ICD-10 诊断编码匹配 MDC 和 ADRG，支持精确匹配和模糊搜索。
"""

import json
import os
import re
from pathlib import Path
from typing import Optional


class DiagnosisMatcher:
    """主诊断匹配器

    根据 ICD-10 诊断编码匹配 MDC 和 ADRG。
    """

    def __init__(self, data_dir: Optional[str] = None):
        """初始化匹配器

        Args:
            data_dir: 数据目录路径，默认为 src 同级目录下的 data/
        """
        if data_dir is None:
            current_file = Path(__file__)
            project_root = current_file.parent.parent
            data_dir = project_root / "data"

        self.data_dir = Path(data_dir)
        self._diagnosis_data: Optional[dict] = None
        self._diagnoses: Optional[list[dict]] = None
        self._code_index: Optional[dict[str, dict]] = None
        self._name_index: Optional[list[dict]] = None

    def _load_json(self, filename: str) -> dict:
        """加载 JSON 文件

        Args:
            filename: 文件名

        Returns:
            解析后的字典
        """
        filepath = self.data_dir / filename
        if not filepath.exists():
            raise FileNotFoundError(f"数据文件不存在: {filepath}")

        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)

    def load_diagnosis_data(self) -> dict:
        """加载诊断数据

        Returns:
            诊断数据字典，包含 diagnoses 列表
        """
        self._diagnosis_data = self._load_json("diagnosis_data.json")
        self._diagnoses = self._diagnosis_data.get("diagnoses", [])
        self._build_indexes()
        return self._diagnosis_data

    def _build_indexes(self) -> None:
        """构建索引以加速查询"""
        if self._diagnoses is None:
            return

        # 构建编码索引（精确匹配）
        self._code_index = {}
        for diag in self._diagnoses:
            code = diag.get("code", "")
            self._code_index[code] = diag

        # 名称索引（用于模糊搜索）
        self._name_index = self._diagnoses

    def _normalize_code(self, code: str) -> str:
        """规范化诊断编码

        去除空格、转换为大写。

        Args:
            code: 原始编码

        Returns:
            规范化后的编码
        """
        return code.strip().upper()

    def _normalize_name(self, name: str) -> str:
        """规范化诊断名称

        转换为小写，去除常见标点符号。

        Args:
            name: 原始名称

        Returns:
            规范化后的名称
        """
        name = name.lower().strip()
        # 保留中文字符、英文字母、数字
        name = re.sub(r"[^\u4e00-\u9fa5a-z0-9]", "", name)
        return name

    def _codes_match(self, code1: str, code2: str) -> bool:
        """判断两个编码是否匹配

        支持前缀匹配，例如 "I21" 可以匹配 "I21.0"。

        Args:
            code1: 编码1
            code2: 编码2

        Returns:
            是否匹配
        """
        code1 = self._normalize_code(code1)
        code2 = self._normalize_code(code2)

        # 精确匹配
        if code1 == code2:
            return True

        # 前缀匹配（支持输入短编码）
        if code2.startswith(code1):
            return True

        # 处理点号分隔的情况（如 I21.0 vs I21）
        base_code1 = code1.split(".")[0] if "." in code1 else code1
        base_code2 = code2.split(".")[0] if "." in code2 else code2

        if base_code1 == base_code2:
            return True

        if base_code2.startswith(base_code1):
            return True

        return False

    def match_mdc(self, icd10_code: str) -> Optional[dict]:
        """根据 ICD-10 编码匹配 MDC

        Args:
            icd10_code: ICD-10 诊断编码，如 "I21.0"

        Returns:
            匹配的 MDC 对象，未找到返回 None
        """
        if self._code_index is None:
            self.load_diagnosis_data()

        # 精确和前缀匹配
        normalized = self._normalize_code(icd10_code)

        # 先尝试精确匹配整个编码
        if normalized in self._code_index:
            diagnosis = self._code_index[normalized]
            return {
                "code": diagnosis.get("mdc_code"),
                "name": self._get_mdc_name(diagnosis.get("mdc_code")),
                "matched_diagnosis": diagnosis,
            }

        # 尝试前缀匹配
        for code, diagnosis in self._code_index.items():
            if self._codes_match(normalized, code):
                return {
                    "code": diagnosis.get("mdc_code"),
                    "name": self._get_mdc_name(diagnosis.get("mdc_code")),
                    "matched_diagnosis": diagnosis,
                }

        return None

    def _get_mdc_name(self, mdc_code: str) -> str:
        """获取 MDC 名称

        Args:
            mdc_code: MDC 编码

        Returns:
            MDC 名称
        """
        mdc_names = {
            "MDC01": "神经系统疾病及功能障碍",
            "MDC05": "循环系统疾病及功能障碍",
            "MDC06": "消化系统疾病及功能障碍",
            "MDC08": "骨骼、关节、结缔组织疾病及功能障碍",
            "MDC14": "妊娠、分娩及产褥期",
        }
        return mdc_names.get(mdc_code, "")

    def match_adrg(self, icd10_code: str) -> Optional[dict]:
        """根据 ICD-10 编码匹配 ADRG

        Args:
            icd10_code: ICD-10 诊断编码

        Returns:
            匹配的 ADRG 信息，包含 adrg_code 和 adrg_name
        """
        if self._code_index is None:
            self.load_diagnosis_data()

        normalized = self._normalize_code(icd10_code)

        # 精确匹配
        if normalized in self._code_index:
            diagnosis = self._code_index[normalized]
            return {
                "code": diagnosis.get("adrg_code"),
                "name": self._get_adrg_name(diagnosis.get("adrg_code")),
                "matched_diagnosis": diagnosis,
            }

        # 尝试前缀匹配
        for code, diagnosis in self._code_index.items():
            if self._codes_match(normalized, code):
                return {
                    "code": diagnosis.get("adrg_code"),
                    "name": self._get_adrg_name(diagnosis.get("adrg_code")),
                    "matched_diagnosis": diagnosis,
                }

        return None

    def _get_adrg_name(self, adrg_code: str) -> str:
        """获取 ADRG 名称

        Args:
            adrg_code: ADRG 编码

        Returns:
            ADRG 名称
        """
        adrg_names = {
            # MDC01
            "ES31": "脑出血及颅内血肿手术",
            "ES33": "脑梗死",
            "ES42": "癫痫和惊厥性癫痫持续状态",
            "ES15": "颅内肿瘤手术",
            "ES21": "帕金森病和运动障碍",
            # MDC05
            "FJ31": "急性心肌梗死",
            "FJ41": "充血性心力衰竭",
            "FJ51": "心律失常及心脏传导障碍",
            "FJ61": "冠状动脉支架手术",
            "FK31": "高血压",
            # MDC06
            "GK31": "阑尾炎手术",
            "GK41": "胆囊炎和胆石症手术",
            "GJ31": "胃和十二指肠溃疡",
            "GJ41": "小肠和大肠非感染性腹泻和胃肠炎",
            "GU31": "消化系统恶性肿瘤手术",
            # MDC08
            "JR31": "髋关节和股骨骨折手术",
            "JR41": "膝关节置换手术",
            "JR51": "脊柱手术",
            "JT31": "骨髓炎和病理性骨折",
            "JU31": "结缔组织疾病",
            # MDC14
            "OB11": "阴道分娩",
            "OB21": "剖宫产手术",
            "OB31": "异位妊娠手术",
            "OC11": "流产相关操作",
            "OD11": "产科危重监护",
        }
        return adrg_names.get(adrg_code, "")

    def fuzzy_search(self, query: str, limit: int = 10) -> list[dict]:
        """模糊搜索诊断

        根据诊断名称进行模糊匹配，支持拼音首字母和中文名称。

        Args:
            query: 搜索关键词
            limit: 返回结果数量限制

        Returns:
            匹配的诊断列表
        """
        if self._name_index is None:
            self.load_diagnosis_data()

        query = query.strip().lower()
        if not query:
            return []

        results = []
        query_normalized = self._normalize_name(query)

        for diag in self._name_index:
            name = diag.get("name", "")
            name_normalized = self._normalize_name(name)

            # 完全包含
            if query_normalized in name_normalized:
                results.append(diag)
                continue

            # 分词匹配
            query_parts = query_normalized
            all_match = True
            for part in query_parts:
                if part not in name_normalized:
                    all_match = False
                    break

            if all_match:
                results.append(diag)

        # 按名称长度排序（短的优先）
        results.sort(key=lambda x: len(x.get("name", "")))

        return results[:limit]

    def get_diagnosis_suggestions(
        self, keyword: str, limit: int = 10
    ) -> list[dict]:
        """获取诊断建议列表

        支持按编码或名称搜索。

        Args:
            keyword: 搜索关键词（编码或名称）
            limit: 返回结果数量限制

        Returns:
            诊断建议列表，每项包含 code, name, mdc_code, adrg_code
        """
        if self._diagnoses is None:
            self.load_diagnosis_data()

        # 尝试作为编码搜索
        if self._code_index and keyword.strip():
            normalized = self._normalize_code(keyword)
            if normalized in self._code_index:
                diag = self._code_index[normalized]
                return [{
                    "code": diag.get("code"),
                    "name": diag.get("name"),
                    "mdc_code": diag.get("mdc_code"),
                    "adrg_code": diag.get("adrg_code"),
                }]

        # 尝试前缀编码匹配
        prefix_results = []
        for code, diag in self._code_index.items():
            if code.startswith(normalized) or self._codes_match(normalized, code):
                prefix_results.append({
                    "code": diag.get("code"),
                    "name": diag.get("name"),
                    "mdc_code": diag.get("mdc_code"),
                    "adrg_code": diag.get("adrg_code"),
                })

        if prefix_results:
            # 按编码长度排序（短的优先）
            prefix_results.sort(key=lambda x: len(x.get("code", "")))
            return prefix_results[:limit]

        # 尝试名称模糊搜索
        fuzzy_results = self.fuzzy_search(keyword, limit)
        return [{
            "code": diag.get("code"),
            "name": diag.get("name"),
            "mdc_code": diag.get("mdc_code"),
            "adrg_code": diag.get("adrg_code"),
        } for diag in fuzzy_results]

    def get_all_diagnoses(self) -> list[dict]:
        """获取所有诊断列表

        Returns:
            所有诊断列表
        """
        if self._diagnoses is None:
            self.load_diagnosis_data()

        return self._diagnoses or []

    def get_diagnosis_count(self) -> int:
        """获取诊断总数

        Returns:
            诊断数量
        """
        if self._diagnoses is None:
            self.load_diagnosis_data()

        return len(self._diagnoses) if self._diagnoses else 0

    def get_diagnoses_by_mdc(self, mdc_code: str) -> list[dict]:
        """获取指定 MDC 下的所有诊断

        Args:
            mdc_code: MDC 编码

        Returns:
            诊断列表
        """
        if self._diagnoses is None:
            self.load_diagnosis_data()

        return [
            diag for diag in self._diagnoses
            if diag.get("mdc_code") == mdc_code
        ]

    def get_diagnoses_by_adrg(self, adrg_code: str) -> list[dict]:
        """获取指定 ADRG 下的所有诊断

        Args:
            adrg_code: ADRG 编码

        Returns:
            诊断列表
        """
        if self._diagnoses is None:
            self.load_diagnosis_data()

        return [
            diag for diag in self._diagnoses
            if diag.get("adrg_code") == adrg_code
        ]