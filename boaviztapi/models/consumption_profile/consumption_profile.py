import dataclasses
import math
import os
from typing import Dict, Optional, List, Tuple, Union

import numpy as np
import pandas as pd
from scipy.optimize import curve_fit

import boaviztapi.utils.fuzzymatch as fuzzymatch
from boaviztapi import config, data_dir
from boaviztapi.dto.usage.usage import WorkloadTime
from boaviztapi.models.boattribute import Boattribute, Status
from boaviztapi.data.archetype import get_component_archetype, get_arch_value

fuzzymatch.pandas()

_cpu_profile_consumption_df = pd.read_csv(
    os.path.join(data_dir, "consumption_profile/cpu/cpu_profile.csv")
)

_memory_type_by_cpu_family = (
    pd.read_csv(os.path.join(data_dir, "consumption_profile/ram/memory_type.csv"))
    .set_index("cpu_family")["memory_type"]
    .to_dict()
)

MIN_POWER = 1  # Minimal power is 1 W


class ConsumptionProfileModel:
    def __iter__(self):
        for attr, value in self.__dict__.items():
            yield attr, value


class RAMConsumptionProfileModel(ConsumptionProfileModel):
    # Power of one DIMM at full load: base + per_gb * DIMM capacity. A DIMM draws
    # roughly fixed power whatever its capacity, so W/GB falls as DIMMs get bigger.
    # Fitted to datasheet and measured values: Micron 128GB DDR5 RDIMM 10 W,
    # DDR5 64GB 5-6.5 W and DDR4 16GB ~4 W at saturated bandwidth (arXiv 2309.05373).
    dimm_base_power = 3.0
    dimm_power_per_gb = 0.055
    # Share of the full-load power drawn at idle (refresh and static power),
    # GreenDIMM (MICRO 2021).
    idle_power_ratio = 0.7
    # DIMM capacity assumed for a memory type when the real DIMM layout is unknown.
    typical_dimm_capacity = {"DDR3": 16, "DDR4": 32, "DDR5": 64}
    default_memory_type = "DDR4"

    def __init__(
        self,
        archetype=get_component_archetype(config.default_ram, "ram").get(
            "consumption_profile"
        ),
    ):
        self.workloads = Boattribute(unit="workload_rate:W")
        self.params = Boattribute()

    @classmethod
    def memory_type_from_cpu_family(cls, cpu_family: Optional[str]) -> str:
        if not cpu_family:
            return cls.default_memory_type
        # Variants such as "Ice Lake-SP" or "Milan-X" share their base family's memory
        return (
            _memory_type_by_cpu_family.get(cpu_family)
            or _memory_type_by_cpu_family.get(cpu_family.split("-")[0])
            or cls.default_memory_type
        )

    def compute_consumption_profile_model(self, ram_capacity) -> Dict[str, float]:
        self.params.value = {
            "a": self.dimm_base_power + self.dimm_power_per_gb * ram_capacity,
            "idle_ratio": self.idle_power_ratio,
        }
        self.params.status = Status.COMPLETED
        self.params.source = (
            f"((dimm_base_power: {self.dimm_base_power}) + "
            f"(dimm_power_per_gb: {self.dimm_power_per_gb}) * "
            f"(ram_capacity: {ram_capacity})) * "
            f"((idle_ratio: {self.idle_power_ratio}) + "
            f"(1 - idle_ratio) * workload / 100)"
        )
        return self.params.value

    def apply_consumption_profile(self, load_percentage: float) -> float:
        idle_ratio = self.params.value["idle_ratio"]
        return self.params.value["a"] * (
            idle_ratio + (1 - idle_ratio) * load_percentage / 100
        )

    def apply_multiple_workloads(self, time_workload: List[WorkloadTime]) -> float:
        total = 0
        for workload in time_workload:
            total += (workload.time_percentage / 100) * self.apply_consumption_profile(
                workload.load_percentage
            )
        return total


class CPUConsumptionProfileModel(ConsumptionProfileModel):
    _TDP_RATIOS_WORKLOAD = [0, 10, 50, 100]
    _TDP_RATIOS = [0.12, 0.32, 0.75, 1.02]

    _DEFAULT_MODEL_BOUNDS = (
        [0, 0, 0, -math.inf],
        [math.inf, math.inf, math.inf, math.inf],
    )
    _MODEL_PARAM_NAME = ["a", "b", "c", "d"]

    def __init__(
        self,
        archetype=get_component_archetype(config.default_cpu, "cpu").get(
            "CONSUMPTION_PROFILE"
        ),
    ):
        self.workloads = Boattribute(unit="workload_rate:W")
        self.params = Boattribute(
            default=get_arch_value(archetype, "params", "default"),
            min=get_arch_value(archetype, "params", "min"),
            max=get_arch_value(archetype, "params", "max"),
        )

    @property
    def list_workloads(self) -> Tuple[List[float], List[float]]:
        load = [item.load_percentage for item in self.workloads.value]
        power = [item.power_watt for item in self.workloads.value]
        return load, power

    def apply_consumption_profile(self, load_percentage: float) -> float:
        power = self.__log_model(
            load_percentage,
            self.params.value["a"],
            self.params.value["b"],
            self.params.value["c"],
            self.params.value["d"],
        )
        if power < MIN_POWER:
            self.params.add_warning(
                "Fitted CPU consumption profile model yielded very low or negative power values, "
                "this can be caused by wrong input data or model initialisation. Power consumption "
                "and usage impacts of the CPU might be false."
            )
        return max(power, MIN_POWER)

    def apply_multiple_workloads(self, time_workload: List[WorkloadTime]) -> float:
        total = 0
        for workload in time_workload:
            total += (workload.time_percentage / 100) * self.apply_consumption_profile(
                workload.load_percentage
            )
        return total

    def compute_consumption_profile_model(
        self,
        cpu_manufacturer: str = None,
        cpu_model_range: str = None,
        cpu_tdp: int = None,
        cpu_name: str = None,
    ) -> Union[Dict[str, float], None]:
        model = self.lookup_consumption_profile(cpu_manufacturer, cpu_model_range)
        if self.workloads.is_set():
            model = self.__compute_model_adaptation(
                base_model=model or self.params.default
            )
            self.params.set_completed(model, source="From workload")

        elif cpu_tdp is not None:
            model = self.__compute_model_adaptation_with_tdp(
                base_model=model or self.params.default, cpu_tdp=cpu_tdp
            )
            self.params.set_completed(model, source="From TDP")

        elif cpu_model_range is not None:
            self.params.set_completed(model, source="From CPU model range")

        return self.params.value

    def __compute_model_adaptation_with_tdp(
        self, base_model: Dict[str, float], cpu_tdp: float
    ) -> Dict[str, float]:
        @dataclasses.dataclass
        class _TDPWorkloadPower:
            load_percentage: float = None
            power_watt: float = None

        self.workloads.set_completed(
            [
                _TDPWorkloadPower(load_percentage=w, power_watt=cpu_tdp * r)
                for w, r in zip(self._TDP_RATIOS_WORKLOAD, self._TDP_RATIOS)
            ]
        )
        return self.__compute_model_adaptation(base_model=base_model)

    def __compute_model_adaptation(
        self, base_model: Dict[str, float]
    ) -> Dict[str, float]:
        base_model_list = self.__model_dict_to_list(base_model)
        bounds = self.__adapt_model_bounds(base_model_list)
        x_data, y_data = self.list_workloads
        popt, _ = curve_fit(
            f=self.__log_model,
            xdata=x_data,
            ydata=y_data,
            p0=base_model_list,
            bounds=bounds,
            max_nfev=10000,  # scipy 1.18 TRF needs more than the default 400 evaluations on some CPU profiles
        )
        return self.__model_list_to_dict(popt.tolist())

    def __adapt_model_bounds(
        self, base_model_list: List[float]
    ) -> Tuple[List[float], List[float]]:
        default_lower_bounds, default_upper_bounds = self._DEFAULT_MODEL_BOUNDS
        lower_bounds, upper_bounds = [], []
        for lower_b, upper_b, model_param in zip(
            default_lower_bounds, default_upper_bounds, base_model_list
        ):
            lower_bounds.append(max(lower_b, model_param - abs(2 * model_param)))
            upper_bounds.append(min(upper_b, model_param + abs(2 * model_param)))
        return lower_bounds, upper_bounds

    def __model_dict_to_list(self, model: Dict[str, float]) -> List[float]:
        return [model[param_name] for param_name in self._MODEL_PARAM_NAME]

    def __model_list_to_dict(self, model: List[float]) -> Dict[str, float]:
        return {
            param_name: param
            for param_name, param in zip(self._MODEL_PARAM_NAME, model)
        }

    @staticmethod
    def __log_model(x: float, a: float, b: float, c: float, d: float) -> float:
        return a * np.log(b * (x + c)) + d

    @staticmethod
    def lookup_consumption_profile(
        cpu_manufacturer: str = None, cpu_model_range: str = None, cpu_name: str = None
    ) -> Optional[Dict[str, float]]:
        sub = _cpu_profile_consumption_df

        if cpu_manufacturer is not None:
            tmp = sub[sub["manufacturer"].fuzzymatch(cpu_manufacturer)]
            if len(tmp) > 0:
                sub = tmp.copy()

        if cpu_model_range is not None:
            tmp = sub[sub["model_range"].fuzzymatch(cpu_model_range)]
            if len(tmp) > 0:
                sub = tmp.copy()

        if len(sub) == 1:
            row = sub.iloc[0]
            return {k: row[k] for k in ["a", "b", "c", "d"]}
        elif len(sub) > 1:
            # Multiple matches found - select the best match
            if cpu_model_range is not None:
                # First, try to find an exact match (case-insensitive)
                exact_match = sub[
                    sub["model_range"].str.lower() == cpu_model_range.lower()
                ]
                if len(exact_match) > 0:
                    row = exact_match.iloc[0]
                    return {k: row[k] for k in ["a", "b", "c", "d"]}
