import ast
import csv
import os
from typing import Any, Union

import pandas as pd

from boaviztapi import data_dir
from boaviztapi.utils.fuzzymatch import fuzzymatch_cloud_instance_name


def get_device_archetype_lst(path: str) -> list[str]:
    df = pd.read_csv(path)
    return df["id"].tolist()


def get_device_archetype_lst_with_type(
    path: str,
    name: str,
) -> list[str]:
    df = pd.read_csv(path)
    df = df[df["device_type"] == name]
    return df["id"].tolist()


def get_component_archetype(
    archetype_name: str, component_type: str
) -> Union[dict, bool]:
    arch = get_archetype(
        archetype_name,
        os.path.join(data_dir, "archetypes/components/" + component_type + ".csv"),
    )
    if not arch:
        return False
    return arch


def get_server_archetype(archetype_name: str) -> Union[dict, bool]:
    arch = get_archetype(
        archetype_name, os.path.join(data_dir, "archetypes/server.csv")
    )
    if not arch:
        return False
    return arch


def get_user_terminal_archetype(
    archetype_name: str, device_type: str
) -> Union[dict, bool]:
    arch = get_archetype(
        archetype_name, os.path.join(data_dir, "archetypes/user_terminal.csv")
    )
    if not arch or arch["device_type"].get("default") != device_type:
        return False
    return arch


def list_cloud_providers() -> list[str]:
    df = pd.read_csv(os.path.join(data_dir, "archetypes/cloud/providers.csv"))
    return df["provider.name"].tolist()


def get_cloud_provider_csv(provider: str) -> Union[str, None]:
    """Instance CSV of a provider listed in providers.csv, else None.

    Only listed names reach the filesystem, so a provider such as "../server"
    cannot point at another file.
    """
    if provider not in list_cloud_providers():
        return None
    csv_path = os.path.join(data_dir, "archetypes/cloud", provider + ".csv")
    return csv_path if os.path.exists(csv_path) else None


def get_cloud_instance_archetype(
    archetype_name: str, provider: str
) -> Union[dict, bool]:
    csv_path = get_cloud_provider_csv(provider)
    if not csv_path:
        return False
    arch = get_archetype(archetype_name, csv_path)
    if not arch:
        return False
    return arch


def fuzzy_get_cloud_instance_archetype(
    archetype_name: str, provider: str
) -> Union[tuple[dict, str], tuple[bool, None]]:
    """
    Try exact match first, then fuzzy-match the instance name against all
    known ids for the provider.

    Returns (archetype_dict, matched_name) on success, (False, None) on miss.
    The caller can compare matched_name to the original request to detect substitution.
    """
    csv_path = get_cloud_provider_csv(provider)
    if not csv_path:
        return False, None

    arch = get_archetype(archetype_name, csv_path)
    if arch:
        return arch, archetype_name

    candidates = get_device_archetype_lst(csv_path)
    matched = fuzzymatch_cloud_instance_name(archetype_name, candidates)
    if matched:
        return get_archetype(matched, csv_path), matched
    return False, None


def get_archetype(archetype_name: str, csv_path: str) -> Union[dict, bool]:
    with open(csv_path, encoding="utf-8") as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            if row["id"].strip() == archetype_name.strip():
                return row2json(row)
    return False


def parse_to_boattribute_json(value: str) -> dict:
    json = {}
    if value == "" or value is None:
        return json
    elif ";" in value:
        values = value.split(";")
        if len(values) == 3:
            json["default"] = convert(values[0])
            json["min"] = convert(values[1])
            json["max"] = convert(values[2])
        if len(values) == 2:
            json["default"] = convert(values[0])
            if convert(values[1]) > convert(values[0]):
                json["min"] = convert(values[0])
                json["max"] = convert(values[1])
            else:
                json["min"] = convert(values[1])
                json["max"] = convert(values[0])
    else:
        json["default"] = convert(value)
    return json


def row2json(archetype: dict) -> dict:
    obj = {}
    for attribute in archetype:
        if attribute == "id":
            continue
        value = parse_to_boattribute_json(archetype[attribute])
        names = attribute.split(".")
        nested_set(obj, names, value)
    obj = set_list(obj)
    return obj


def nested_set(dic: dict, keys: list[str], value: Any) -> None:
    for key in keys[:-1]:
        dic = dic.setdefault(key, {})
    dic[keys[-1]] = value


def set_list(obj: dict) -> dict:
    if obj.get("configuration") is not None:
        if obj.get("configuration").get("disk"):
            obj["configuration"]["disk"] = [obj["configuration"]["disk"]]
        if obj.get("configuration").get("ram"):
            obj["configuration"]["ram"] = [obj["configuration"]["ram"]]
    return obj


def get_arch_value(
    archetype: dict, attribute: str, key: str, default: Any = None
) -> Any:
    if not archetype:
        return default
    if archetype.get(attribute) is not None:
        if archetype.get(attribute).get(key) is not None:
            return archetype.get(attribute).get(key)
    return default


def get_arch_component(
    archetype: dict, component_name: str, default: Any = None
) -> Any:
    if not archetype:
        return default
    if archetype.get(component_name) is not None:
        if component_name != "USAGE" and archetype.get("USAGE") is not None:
            archetype[component_name]["USAGE"] = archetype.get("USAGE")
        return archetype.get(component_name)
    return default


def get_iot_device_archetype(archetype_name: str) -> Union[dict, bool]:
    arch = get_archetype(
        archetype_name, os.path.join(data_dir, "archetypes/iot_device.csv")
    )
    if not arch:
        return False
    return arch


def convert(value: str) -> float | dict | str:
    try:
        value_float = float(value)
        return value_float
    except ValueError:
        if "{" in value and "}" in value or "[" in value and "]" in value:
            try:
                value_dict = ast.literal_eval(value)
                if isinstance(value_dict, dict):
                    return value_dict
            except ValueError:
                pass

    return value


def get_cloud_region_mapping(provider: str, region: str) -> Union[str, None]:
    """
    Map a cloud provider region to a NATO usage_location code.

    Args:
        provider: Cloud provider name (aws, azure, gcp, etc.)
        region: Cloud region identifier

    Returns:
        NATO country code if mapping exists, None otherwise
    """
    regions_path = os.path.join(data_dir, "archetypes/cloud/regions.csv")
    if not os.path.exists(regions_path):
        return None

    with open(regions_path, encoding="utf-8") as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            if (
                row["provider"].strip() == provider.strip()
                and row["region"].strip() == region.strip()
            ):
                return row["usage_location"].strip()
    return None


def list_cloud_regions(provider: str = None) -> list[dict]:
    """
    List of available cloud regions, optionally filtered by provider.

    Args:
        provider: Optional cloud provider name to filter by

    Returns:
        List of dicts with 'provider' and 'region' keys
    """
    regions_path = os.path.join(data_dir, "archetypes/cloud/regions.csv")
    if not os.path.exists(regions_path):
        return []

    regions = []
    with open(regions_path, encoding="utf-8") as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            if provider is None or row["provider"].strip() == provider.strip():
                regions.append(
                    {
                        "provider": row["provider"].strip(),
                        "region": row["region"].strip(),
                    }
                )
    return regions
