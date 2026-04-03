"""DRG 规则数据加载器

负责加载和验证 MDC、ADRG、DRG、CC/MCC 等规则数据。
"""

import json
import os
from pathlib import Path
from typing import Optional


class RuleLoader:
    """DRG 规则数据加载器"""

    def __init__(self, data_dir: Optional[str] = None):
        """初始化加载器

        Args:
            data_dir: 数据目录路径，默认为 src 同级目录下的 data/
        """
        if data_dir is None:
            # 默认使用 src 同级目录下的 data/
            current_file = Path(__file__)
            project_root = current_file.parent.parent
            data_dir = project_root / "data"

        self.data_dir = Path(data_dir)
        self._mdc_data: Optional[dict] = None
        self._adrg_data: Optional[dict] = None
        self._drg_data: Optional[dict] = None
        self._default_rate: Optional[float] = None

    def _load_json(self, filename: str) -> dict:
        """加载 JSON 文件

        Args:
            filename: 文件名

        Returns:
            解析后的字典

        Raises:
            FileNotFoundError: 文件不存在
            json.JSONDecodeError: JSON 解析失败
        """
        filepath = self.data_dir / filename
        if not filepath.exists():
            raise FileNotFoundError(f"数据文件不存在: {filepath}")

        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)

    def load_mdc_data(self) -> dict:
        """加载 MDC 数据

        Returns:
            MDC 数据字典，包含 mdcs 列表
        """
        self._mdc_data = self._load_json("mdc_data.json")
        return self._mdc_data

    def load_adrg_data(self) -> dict:
        """加载 ADRG 数据

        Returns:
            ADRG 数据字典，包含 adrgs 列表
        """
        self._adrg_data = self._load_json("adrg_data.json")
        return self._adrg_data

    def get_mdc_data(self) -> dict:
        """获取已加载的 MDC 数据

        Returns:
            MDC 数据字典

        Raises:
            RuntimeError: 数据尚未加载
        """
        if self._mdc_data is None:
            self.load_mdc_data()
        return self._mdc_data

    def get_adrg_data(self) -> dict:
        """获取已加载的 ADRG 数据

        Returns:
            ADRG 数据字典

        Raises:
            RuntimeError: 数据尚未加载
        """
        if self._adrg_data is None:
            self.load_adrg_data()
        return self._adrg_data

    def get_all_mdcs(self) -> list[dict]:
        """获取所有 MDC 列表

        Returns:
            MDC 对象列表
        """
        data = self.get_mdc_data()
        return data.get("mdcs", [])

    def get_all_adrgs(self) -> list[dict]:
        """获取所有 ADRG 列表

        Returns:
            ADRG 对象列表
        """
        data = self.get_adrg_data()
        return data.get("adrgs", [])

    def get_mdc_by_code(self, code: str) -> Optional[dict]:
        """根据编码获取 MDC

        Args:
            code: MDC 编码，如 "MDC01"

        Returns:
            MDC 对象，未找到返回 None
        """
        mdcs = self.get_all_mdcs()
        for mdc in mdcs:
            if mdc.get("code") == code:
                return mdc
        return None

    def get_adrg_by_code(self, code: str) -> Optional[dict]:
        """根据编码获取 ADRG

        Args:
            code: ADRG 编码，如 "ES31"

        Returns:
            ADRG 对象，未找到返回 None
        """
        adrgs = self.get_all_adrgs()
        for adrg in adrgs:
            if adrg.get("code") == code:
                return adrg
        return None

    def get_adrgs_for_mdc(self, mdc_code: str) -> list[dict]:
        """获取指定 MDC 下的所有 ADRG

        Args:
            mdc_code: MDC 编码

        Returns:
            ADRG 对象列表
        """
        mdc = self.get_mdc_by_code(mdc_code)
        if mdc is None:
            return []

        adrg_codes = mdc.get("adrg_codes", [])
        result = []
        for code in adrg_codes:
            adrg = self.get_adrg_by_code(code)
            if adrg is not None:
                result.append(adrg)
        return result

    def validate_mdc_adrg_consistency(self) -> tuple[bool, list[str]]:
        """验证 MDC 和 ADRG 数据的一致性

        检查点：
        1. 每个 MDC 引用的 ADRG 编码是否都存在于 ADRG 列表中
        2. 每个 ADRG 的 mdc_code 是否指向一个存在的 MDC

        Returns:
            (是否通过, 错误信息列表)
        """
        errors = []

        # 获取所有 ADRG 并建立编码索引
        all_adrgs = self.get_all_adrgs()
        adrg_codes = set(adrg.get("code") for adrg in all_adrgs)

        # 检查每个 MDC 引用的 ADRG 是否都存在
        for mdc in self.get_all_mdcs():
            mdc_code = mdc.get("code")
            adrg_codes_in_mdc = mdc.get("adrg_codes", [])

            for adrg_code in adrg_codes_in_mdc:
                if adrg_code not in adrg_codes:
                    errors.append(
                        f"MDC {mdc_code} 引用的 ADRG {adrg_code} 不存在"
                    )

        # 检查每个 ADRG 的 mdc_code 是否指向存在的 MDC
        all_mdcs = self.get_all_mdcs()
        mdc_codes = set(mdc.get("code") for mdc in all_mdcs)

        for adrg in all_adrgs:
            adrg_code = adrg.get("code")
            mdc_code = adrg.get("mdc_code")

            if mdc_code not in mdc_codes:
                errors.append(
                    f"ADRG {adrg_code} 引用的 MDC {mdc_code} 不存在"
                )

        return (len(errors) == 0, errors)

    def get_mdc_summary(self) -> dict:
        """获取 MDC 统计摘要

        Returns:
            包含统计信息的字典
        """
        mdcs = self.get_all_mdcs()
        return {
            "total_mdc_count": len(mdcs),
            "mdc_codes": [mdc.get("code") for mdc in mdcs],
        }

    def get_adrg_summary(self) -> dict:
        """获取 ADRG 统计摘要

        Returns:
            包含统计信息的字典
        """
        adrgs = self.get_all_adrgs()
        return {
            "total_adrg_count": len(adrgs),
            "adrg_codes": [adrg.get("code") for adrg in adrgs],
        }

    def load_drg_data(self) -> dict:
        """加载 DRG 数据

        Returns:
            DRG 数据字典，包含 drgs 列表和 default_rate
        """
        self._drg_data = self._load_json("drg_data.json")
        self._default_rate = self._drg_data.get("default_rate", 10000)
        return self._drg_data

    def load_cc_mcc_data(self) -> dict:
        """加载 CC/MCC 列表数据

        CC/MCC 数据嵌入在 DRG 数据中，此方法确保 DRG 数据已加载。

        Returns:
            DRG 数据字典（包含 cc_list 和 mcc_list）
        """
        if self._drg_data is None:
            self.load_drg_data()
        return self._drg_data

    def get_drg_data(self) -> dict:
        """获取已加载的 DRG 数据

        Returns:
            DRG 数据字典

        Raises:
            RuntimeError: 数据尚未加载
        """
        if self._drg_data is None:
            self.load_drg_data()
        return self._drg_data

    def get_all_drgs(self) -> list[dict]:
        """获取所有 DRG 列表

        Returns:
            DRG 对象列表
        """
        data = self.get_drg_data()
        return data.get("drgs", [])

    def get_drg_by_code(self, code: str) -> Optional[dict]:
        """根据编码获取 DRG

        Args:
            code: DRG 编码，如 "ES31A"

        Returns:
            DRG 对象，未找到返回 None
        """
        drgs = self.get_all_drgs()
        for drg in drgs:
            if drg.get("code") == code:
                return drg
        return None

    def get_drgs_for_adrg(self, adrg_code: str) -> list[dict]:
        """获取指定 ADRG 下的所有 DRG

        Args:
            adrg_code: ADRG 编码

        Returns:
            DRG 对象列表
        """
        drgs = self.get_all_drgs()
        result = []
        for drg in drgs:
            if drg.get("adrg_code") == adrg_code:
                result.append(drg)
        return result

    def get_cc_mcc_for_drg(self, drg_code: str) -> tuple[list[dict], list[dict]]:
        """获取指定 DRG 的 CC 和 MCC 列表

        Args:
            drg_code: DRG 编码

        Returns:
            (CC列表, MCC列表) 元组，每个列表包含 {code, name} 字典
        """
        drg = self.get_drg_by_code(drg_code)
        if drg is None:
            return ([], [])

        cc_list = drg.get("cc_list", [])
        mcc_list = drg.get("mcc_list", [])
        return (cc_list, mcc_list)

    def get_default_rate(self) -> float:
        """获取默认费率

        Returns:
            默认费率
        """
        if self._default_rate is None:
            self.load_drg_data()
        return self._default_rate

    def get_drg_summary(self) -> dict:
        """获取 DRG 统计摘要

        Returns:
            包含统计信息的字典
        """
        drgs = self.get_all_drgs()
        return {
            "total_drg_count": len(drgs),
            "drg_codes": [drg.get("code") for drg in drgs],
            "default_rate": self.get_default_rate(),
        }

    def validate_drg_consistency(self) -> tuple[bool, list[str]]:
        """验证 DRG 数据的一致性

        检查点：
        1. 每个 DRG 的 adrg_code 是否指向存在的 ADRG
        2. 每个 DRG 是否有有效的权重值
        3. 每个 DRG 是否有 cc_list 和 mcc_list

        Returns:
            (是否通过, 错误信息列表)
        """
        errors = []

        # 获取所有 ADRG 并建立编码索引
        all_adrgs = self.get_all_adrgs()
        adrg_codes = set(adrg.get("code") for adrg in all_adrgs)

        # 检查每个 DRG
        for drg in self.get_all_drgs():
            drg_code = drg.get("code")
            adrg_code = drg.get("adrg_code")

            # 检查 adrg_code 是否有效
            if adrg_code not in adrg_codes:
                errors.append(
                    f"DRG {drg_code} 引用的 ADRG {adrg_code} 不存在"
                )

            # 检查权重是否有效
            weight = drg.get("weight")
            if weight is None or weight <= 0:
                errors.append(
                    f"DRG {drg_code} 的权重无效: {weight}"
                )

            # 检查 cc_list 和 mcc_list 是否存在
            if "cc_list" not in drg:
                errors.append(f"DRG {drg_code} 缺少 cc_list")
            if "mcc_list" not in drg:
                errors.append(f"DRG {drg_code} 缺少 mcc_list")

        return (len(errors) == 0, errors)
