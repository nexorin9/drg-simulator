"""手术操作匹配模块

根据 ICD-9-CM-3 手术操作编码匹配 ADRG，支持精确匹配和模糊搜索。
"""

import json
import os
import re
from pathlib import Path
from typing import Optional


class ProcedureMatcher:
    """手术操作匹配器

    根据 ICD-9-CM-3 手术操作编码匹配 ADRG。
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
        self._procedure_data: Optional[dict] = None
        self._procedures: Optional[list[dict]] = None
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

    def load_procedure_data(self) -> dict:
        """加载手术操作数据

        Returns:
            手术操作数据字典，包含 procedures 列表
        """
        self._procedure_data = self._load_json("procedure_mapping.json")
        self._procedures = self._procedure_data.get("procedures", [])
        self._build_indexes()
        return self._procedure_data

    def _build_indexes(self) -> None:
        """构建索引以加速查询"""
        if self._procedures is None:
            return

        # 构建编码索引（精确匹配）
        self._code_index = {}
        for proc in self._procedures:
            code = proc.get("code", "")
            self._code_index[code] = proc

        # 名称索引（用于模糊搜索）
        self._name_index = self._procedures

    def _normalize_code(self, code: str) -> str:
        """规范化手术操作编码

        去除空格、转换为大写。

        Args:
            code: 原始编码

        Returns:
            规范化后的编码
        """
        return code.strip().upper()

    def _normalize_name(self, name: str) -> str:
        """规范化手术操作名称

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

        支持前缀匹配，例如 "36" 可以匹配 "36.06"。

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

        # 处理点号分隔的情况（如 36.06 vs 36）
        base_code1 = code1.split(".")[0] if "." in code1 else code1
        base_code2 = code2.split(".")[0] if "." in code2 else code2

        # 如果输入编码是目标编码的前缀
        if base_code2.startswith(base_code1):
            return True

        return False

    def match_adrg(self, procedure_code: str) -> list[dict]:
        """根据手术操作编码匹配 ADRG

        Args:
            procedure_code: ICD-9-CM-3 手术操作编码，如 "36.06"

        Returns:
            匹配的 ADRG 列表，每个 ADRG 包含 code 和 name
        """
        if self._code_index is None:
            self.load_procedure_data()

        if procedure_code is None:
            return []

        normalized = self._normalize_code(procedure_code)
        results = []

        # 精确匹配
        if normalized in self._code_index:
            procedure = self._code_index[normalized]
            adrg_codes = procedure.get("adrg_codes", [])
            for adrg_code in adrg_codes:
                results.append({
                    "code": adrg_code,
                    "name": self._get_adrg_name(adrg_code),
                    "matched_procedure": procedure,
                })
            return results

        # 尝试前缀匹配
        for code, procedure in self._code_index.items():
            if self._codes_match(normalized, code):
                adrg_codes = procedure.get("adrg_codes", [])
                for adrg_code in adrg_codes:
                    results.append({
                        "code": adrg_code,
                        "name": self._get_adrg_name(adrg_code),
                        "matched_procedure": procedure,
                    })

        # 去重（同一个 ADRG 可能被多个手术匹配）
        seen = set()
        unique_results = []
        for r in results:
            if r["code"] not in seen:
                seen.add(r["code"])
                unique_results.append(r)

        return unique_results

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
        """模糊搜索手术操作

        根据手术操作名称进行模糊匹配。

        Args:
            query: 搜索关键词
            limit: 返回结果数量限制

        Returns:
            匹配的手术操作列表
        """
        if self._name_index is None:
            self.load_procedure_data()

        query = query.strip().lower()
        if not query:
            return []

        results = []
        query_normalized = self._normalize_name(query)

        for proc in self._name_index:
            name = proc.get("name", "")
            name_normalized = self._normalize_name(name)

            # 完全包含
            if query_normalized in name_normalized:
                results.append(proc)
                continue

            # 分词匹配
            query_parts = query_normalized
            all_match = True
            for part in query_parts:
                if part not in name_normalized:
                    all_match = False
                    break

            if all_match:
                results.append(proc)

        # 按名称长度排序（短的优先）
        results.sort(key=lambda x: len(x.get("name", "")))

        return results[:limit]

    def get_procedure_suggestions(
        self, keyword: str, limit: int = 10
    ) -> list[dict]:
        """获取手术操作建议列表

        支持按编码或名称搜索。

        Args:
            keyword: 搜索关键词（编码或名称）
            limit: 返回结果数量限制

        Returns:
            手术操作建议列表，每项包含 code, name, adrg_codes
        """
        if self._procedures is None:
            self.load_procedure_data()

        # 尝试作为编码搜索
        if self._code_index and keyword.strip():
            normalized = self._normalize_code(keyword)
            if normalized in self._code_index:
                proc = self._code_index[normalized]
                return [{
                    "code": proc.get("code"),
                    "name": proc.get("name"),
                    "adrg_codes": proc.get("adrg_codes", []),
                }]

        # 尝试前缀编码匹配
        prefix_results = []
        for code, proc in self._code_index.items():
            if code.startswith(normalized) or self._codes_match(normalized, code):
                prefix_results.append({
                    "code": proc.get("code"),
                    "name": proc.get("name"),
                    "adrg_codes": proc.get("adrg_codes", []),
                })

        if prefix_results:
            # 按编码长度排序（短的优先）
            prefix_results.sort(key=lambda x: len(x.get("code", "")))
            return prefix_results[:limit]

        # 尝试名称模糊搜索
        fuzzy_results = self.fuzzy_search(keyword, limit)
        return [{
            "code": proc.get("code"),
            "name": proc.get("name"),
            "adrg_codes": proc.get("adrg_codes", []),
        } for proc in fuzzy_results]

    def get_all_procedures(self) -> list[dict]:
        """获取所有手术操作列表

        Returns:
            所有手术操作列表
        """
        if self._procedures is None:
            self.load_procedure_data()

        return self._procedures or []

    def get_procedure_count(self) -> int:
        """获取手术操作总数

        Returns:
            手术操作数量
        """
        if self._procedures is None:
            self.load_procedure_data()

        return len(self._procedures) if self._procedures else 0

    def get_procedures_by_adrg(self, adrg_code: str) -> list[dict]:
        """获取指定 ADRG 下的所有手术操作

        Args:
            adrg_code: ADRG 编码

        Returns:
            手术操作列表
        """
        if self._procedures is None:
            self.load_procedure_data()

        return [
            proc for proc in self._procedures
            if adrg_code in proc.get("adrg_codes", [])
        ]